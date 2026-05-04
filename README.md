# multi-agent

A multi-agent coding assistant where Claude plans and reviews, and Qwen writes code.

## How it works

1. **Planner** (Claude) breaks the user request into tasks
2. **Coder** (Qwen via MCP) writes tests first, then a unified diff patch for each task
3. **Sandbox** applies the patch and runs the tests
4. **Reviewer** (Claude) inspects the outcome — pass/fail, failing test names, traceback — and returns `APPROVED` or a one-paragraph flag
5. Tasks in each batch of 3 run in parallel, each in an isolated **git worktree**; approved tasks are auto-merged, flagged ones left as branches for manual review

## Project layout

```
main.py          FastAPI app + SSE endpoint orchestrating the pipeline
sandbox.py       apply_patch (patch -p1 + black) and run_tests
worktree.py      git worktree helpers (create, commit, merge, cleanup)
agents/
  planner.py     Claude: request → list of tasks
  coder.py       Qwen: task → validated patch + test command
  reviewer.py    Claude: outcome → APPROVED or flag
static/
  index.html     Single-page web UI (SSE-driven)
tests/           pytest suite for all modules
```

## Requirements

- Python 3.11+
- `uv` for package management
- `patch` CLI (standard on Linux/macOS)
- `black` (installed as a dev dependency)
- Anthropic API key (`ANTHROPIC_API_KEY`)
- Qwen API key (`QWEN_API_KEY`) — OpenAI-compatible endpoint

## Setup

```bash
uv sync
```

## Run

```bash
export ANTHROPIC_API_KEY=...
export QWEN_API_KEY=...
# Optional overrides:
# export QWEN_BASE_URL=https://ki-chat.uni-mainz.de/api
# export ACT_MODEL="Qwen3 235B VL"

uv run uvicorn main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`, enter a request and the path to the target project, and click Run.

## Run tests

```bash
uv run pytest
```

## Git worktree isolation

When the target `cwd` is a git repo, each task runs in a temporary worktree on its own branch (`agent-{run_id}-{task_index}`). On success:

- Tests pass + approved → auto-merged into the current branch, worktree and branch deleted
- Tests pass + flagged → branch committed and left for manual review, branch name shown in UI
- Tests fail → branch deleted, no changes to `cwd`

If `cwd` is not a git repo, tasks run directly in `cwd` (no isolation).

## Claude Code skill

A `/use-qwen` skill is installed globally at `~/.claude/skills/use-qwen/SKILL.md`. Any Claude Code session can invoke it to follow the same delegation protocol without loading this project.
