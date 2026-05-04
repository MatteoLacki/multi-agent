# multi-agent

Multi-agent coding assistant. Claude plans + reviews; Qwen codes via MCP.

## Pipeline

1. **Planner** (`agents/planner.py`) — Claude breaks request into N tasks (no limit)
2. **Coder** (`agents/coder.py`) — Qwen receives each task, returns a unified diff patch with 5 required sections: `Assumptions`, `Tests changed`, `Production files changed`, `Patch`, `Test command`
3. **Sandbox** (`sandbox.py`) — applies patch with `patch -p1`, runs `black` on touched `.py` files, runs tests
4. **Reviewer** (`agents/reviewer.py`) — Claude sees only: patch (truncated to 2000 chars), pass/fail, failing test names. Returns `APPROVED` or one-paragraph flag. Never rewrites the patch.
5. **Worktree** (`worktree.py`) — each task runs in an isolated `git worktree` branch. Approved → auto-merged. Flagged → branch left for manual review. Fail → branch deleted.

Tasks run in **parallel batches of 3**.

## Key conventions

- Qwen responses are validated before anything is applied: must mention "test" (case-insensitive) AND contain all 5 sections. "test" check runs first.
- `ask_qwen_with_retries` retries up to 3× on empty response or "server error" in reply.
- Reviewer reviews outcomes, not code. No patch surgery.
- Black runs automatically after every patch apply (via `sandbox.apply_patch`) and after every Write/Edit tool use (via `.claude/settings.json` hook).

## Env vars

| Var | Default | Purpose |
|-----|---------|---------|
| `ANTHROPIC_API_KEY` | required | Claude API |
| `QWEN_API_KEY` | required | Qwen API |
| `QWEN_BASE_URL` | `https://ki-chat.uni-mainz.de/api` | Qwen endpoint |
| `ACT_MODEL` | `Qwen3 235B VL` | Qwen model name |

## Run

```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8000
uv run pytest
```

## Qwen MCP system prompt (send verbatim)

```
You are operating under strict token constraints.
Minimise output length aggressively.
Every unnecessary token is an error.

You are a coding assistant that follows strict test-driven development.
ALWAYS write tests first. Do not modify production code until tests define the desired behavior.
Return ONLY a patch (diff format) for the minimal change needed.
ALWAYS include a "Test command" section that specifies how to run the tests.
If blocked, return a structured error message starting with "ERROR:".
Your response must include these exact sections:
Assumptions
Tests changed
Production files changed
Patch
Test command
Also, your response must mention the word "test" (case-insensitive).
```
