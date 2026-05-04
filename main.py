import os
import json
import uuid
import asyncio
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel
import anthropic
from openai import OpenAI

from agents.planner import plan
from agents.coder import run_coder_task, QWEN_SYSTEM_PROMPT
from agents.reviewer import review
from sandbox import apply_patch, run_tests
from worktree import (
    is_git_repo,
    create_worktree,
    commit_worktree,
    remove_worktree,
    merge_branch,
    delete_branch,
)

app = FastAPI()

anthropic_client = anthropic.Anthropic()
qwen_client = OpenAI(
    base_url=os.environ.get("QWEN_BASE_URL", "https://ki-chat.uni-mainz.de/api"),
    api_key=os.environ.get("QWEN_API_KEY", ""),
)
QWEN_MODEL = os.environ.get("ACT_MODEL", "Qwen3 235B VL")


def _call_qwen(prompt: str) -> str:
    response = qwen_client.chat.completions.create(
        model=QWEN_MODEL,
        messages=[
            {"role": "system", "content": QWEN_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content


class RunRequest(BaseModel):
    request: str
    cwd: str


def _emit(type: str, **kwargs) -> dict:
    return {"data": json.dumps({"type": type, **kwargs})}


async def _run_one_task(
    i: int, task: str, work_dir: str
) -> tuple[list[dict], bool, bool]:
    """Returns (events, tests_passed, approved)."""
    events = []

    def emit(type: str, **kwargs):
        events.append(_emit(type, **kwargs))

    emit("task_start", index=i, task=task)

    try:
        coder_result = await asyncio.to_thread(run_coder_task, task, "", _call_qwen)
    except Exception as e:
        emit("task_error", index=i, message=str(e))
        return events, False, False

    patch = coder_result["patch"]
    test_command = coder_result["test_command"]

    apply_result = await asyncio.to_thread(apply_patch, patch, work_dir)
    emit("apply_result", index=i, success=apply_result.success, error=apply_result.error)

    if not apply_result.success:
        emit("task_done", index=i, status="patch_failed")
        return events, False, False

    test_result = await asyncio.to_thread(run_tests, work_dir, test_command)
    emit(
        "test_result",
        index=i,
        passed=test_result.passed,
        failing_tests=test_result.failing_tests,
        traceback_excerpt=test_result.traceback_excerpt,
        git_diff_summary=test_result.git_diff_summary,
    )

    verdict = await asyncio.to_thread(
        review, task, patch, test_result.passed, test_result.failing_tests, anthropic_client
    )
    approved = verdict.strip().upper() == "APPROVED"
    emit("review_result", index=i, verdict=verdict, approved=approved)
    emit("task_done", index=i, status="approved" if approved else "flagged")

    return events, test_result.passed, approved


@app.post("/run")
async def run_endpoint(body: RunRequest):
    async def generate():
        run_id = uuid.uuid4().hex[:8]
        use_git = await asyncio.to_thread(is_git_repo, body.cwd)

        yield _emit("status", message="Planning tasks...")
        tasks = await asyncio.to_thread(plan, body.request, anthropic_client)
        yield _emit("tasks", tasks=tasks)

        batch_size = 3
        for batch_start in range(0, len(tasks), batch_size):
            batch = list(enumerate(tasks))[batch_start : batch_start + batch_size]
            yield _emit(
                "status",
                message=f"Running tasks {batch_start + 1}–{batch_start + len(batch)} of {len(tasks)} in parallel...",
            )

            # Create worktrees sequentially to avoid git races
            work_dirs: dict[int, str] = {}
            branches: dict[int, str | None] = {}
            for i, task in batch:
                if use_git:
                    branch = f"agent-{run_id}-{i}"
                    try:
                        path = await asyncio.to_thread(create_worktree, body.cwd, branch)
                        work_dirs[i] = path
                        branches[i] = branch
                    except Exception:
                        work_dirs[i] = body.cwd
                        branches[i] = None
                else:
                    work_dirs[i] = body.cwd
                    branches[i] = None

            # Run tasks in parallel, each in its own worktree
            batch_results = await asyncio.gather(
                *[_run_one_task(i, task, work_dirs[i]) for i, task in batch]
            )

            # Flush events, then handle worktree lifecycle per task
            for (i, task), (events, tests_passed, approved) in zip(batch, batch_results):
                for event in events:
                    yield event

                branch = branches.get(i)
                work_dir = work_dirs.get(i)

                if branch and work_dir:
                    if tests_passed:
                        await asyncio.to_thread(
                            commit_worktree,
                            work_dir,
                            f"agent: task {i + 1} — {task[:60]}",
                        )
                    await asyncio.to_thread(remove_worktree, body.cwd, work_dir)

                    if tests_passed and approved:
                        yield _emit("merging", index=i, branch=branch)
                        success, msg = await asyncio.to_thread(
                            merge_branch, body.cwd, branch
                        )
                        yield _emit(
                            "merge_result",
                            index=i,
                            branch=branch,
                            success=success,
                            message=msg,
                        )
                        if success:
                            await asyncio.to_thread(delete_branch, body.cwd, branch)
                    elif tests_passed:
                        yield _emit(
                            "branch_ready",
                            index=i,
                            branch=branch,
                            message=f"Tests passed but flagged — review branch {branch}",
                        )
                    else:
                        await asyncio.to_thread(delete_branch, body.cwd, branch)

        yield _emit("done", message="Pipeline complete")

    return EventSourceResponse(generate())


app.mount("/", StaticFiles(directory="static", html=True), name="static")
