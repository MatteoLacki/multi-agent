from typing import Callable

QWEN_SYSTEM_PROMPT = """You are operating under strict token constraints.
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
Also, your response must mention the word "test" (case-insensitive)."""

def build_coder_prompt(task: str, context: str) -> str:
    return f"""Task: {task}

Context:
{context}

Please respond according to the system prompt above."""

def ask_qwen_with_retries(call_fn: Callable[[str], str], prompt: str, k: int = 3) -> str:
    for attempt in range(k):
        response = call_fn(prompt)
        if response and "server error" not in response.lower():
            return response
    raise RuntimeError(f"Failed after {k} retries")

def validate_qwen_answer(answer: str) -> None:
    if "test" not in answer.lower():
        raise ValueError("Response must mention 'test' (case-insensitive)")
    required_sections = [
        "Assumptions",
        "Tests changed",
        "Production files changed",
        "Patch",
        "Test command"
    ]
    for section in required_sections:
        if section not in answer:
            raise ValueError(f"Missing section: {section}")

def run_coder_task(task: str, context: str, call_fn: Callable[[str], str], max_test_retries: int = 3) -> dict:
    prompt = build_coder_prompt(task, context)
    raw_answer = ask_qwen_with_retries(call_fn, prompt, max_test_retries)
    validate_qwen_answer(raw_answer)

    patch_start = raw_answer.find("Patch\n") + len("Patch\n")
    patch_end = raw_answer.find("\nTest command", patch_start)
    patch = raw_answer[patch_start:patch_end].strip() if patch_end != -1 else ""

    test_command_start = raw_answer.find("Test command\n") + len("Test command\n")
    test_command = raw_answer[test_command_start:].strip()

    return {
        "patch": patch,
        "test_command": test_command,
        "raw_answer": raw_answer
    }
