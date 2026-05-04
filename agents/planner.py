import anthropic


def plan(request: str, client: anthropic.Anthropic) -> list[str]:
    system_prompt = (
        "Break the following request into distinct tasks. "
        "Return ONLY a numbered list, one task per line, with no additional text. "
        "Example format:\n"
        "1. Task one\n"
        "2. Task two\n"
        "3. Task three"
    )

    response = client.messages.create(
        model="claude-sonnet-4-6",
        system=system_prompt,
        messages=[{"role": "user", "content": request}],
        max_tokens=1024,
    )

    lines = response.content[0].text.strip().splitlines()
    return [line.split(".", 1)[1].strip() for line in lines if "." in line]
