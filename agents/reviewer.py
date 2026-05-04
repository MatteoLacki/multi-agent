import anthropic

def review(task: str, patch: str, test_result_passed: bool, failing_tests: list[str], client: anthropic.Anthropic) -> str:
    system_prompt = (
        "Return APPROVED if tests pass and patch looks correct, "
        "otherwise return a single short paragraph describing the problem. No other text."
    )
    truncated_patch = patch[:2000]
    user_message = (
        f"Task: {task}\n"
        f"Patch (truncated to 2000 chars): {truncated_patch}\n"
        f"Tests passed: {test_result_passed}\n"
        f"Failing tests: {failing_tests}"
    )
    response = client.messages.create(
        model="claude-sonnet-4-6",
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
        max_tokens=100
    )
    return response.content[0].text
