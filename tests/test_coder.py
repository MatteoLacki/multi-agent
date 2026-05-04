import pytest
from agents.coder import (
    QWEN_SYSTEM_PROMPT,
    build_coder_prompt,
    ask_qwen_with_retries,
    validate_qwen_answer,
    run_coder_task
)
from typing import Callable

def test_qwen_system_prompt_contains_required_instructions():
    prompt_lower = QWEN_SYSTEM_PROMPT.lower()
    assert "write tests first" in prompt_lower
    assert "not" in prompt_lower and "production code" in prompt_lower and "tests" in prompt_lower
    assert "patch" in prompt_lower
    assert "test command" in prompt_lower
    assert "structured error" in prompt_lower
    assert "Assumptions" in QWEN_SYSTEM_PROMPT
    assert "Tests changed" in QWEN_SYSTEM_PROMPT
    assert "Production files changed" in QWEN_SYSTEM_PROMPT
    assert "Patch" in QWEN_SYSTEM_PROMPT
    assert "Test command" in QWEN_SYSTEM_PROMPT

def test_build_coder_prompt_includes_task_and_context():
    task = "Fix bug in add function"
    context = "The add function returns wrong result for negative numbers."
    prompt = build_coder_prompt(task, context)
    assert task in prompt
    assert context in prompt

def test_ask_qwen_with_retries_retries_on_empty():
    call_count = 0
    def mock_call_fn(prompt):
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            return ""
        return "valid response"

    result = ask_qwen_with_retries(mock_call_fn, "prompt", k=3)
    assert result == "valid response"
    assert call_count == 3

def test_ask_qwen_with_retries_retries_on_server_error():
    call_count = 0
    def mock_call_fn(prompt):
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            return "server error occurred"
        return "valid response"

    result = ask_qwen_with_retries(mock_call_fn, "prompt", k=3)
    assert result == "valid response"
    assert call_count == 3

def test_ask_qwen_with_retries_succeeds_on_valid():
    def mock_call_fn(prompt):
        return "valid response"

    result = ask_qwen_with_retries(mock_call_fn, "prompt", k=3)
    assert result == "valid response"

def test_ask_qwen_with_retries_raises_after_k_failures():
    def mock_call_fn(prompt):
        return ""

    with pytest.raises(RuntimeError, match="Failed after 2 retries"):
        ask_qwen_with_retries(mock_call_fn, "prompt", k=2)

def test_validate_qwen_answer_passes_with_all_sections():
    answer = """Assumptions
Some assumptions here

Tests changed
test_file.py

Production files changed
src/file.py

Patch
diff --git a/src/file.py b/src/file.py
index 123..456 100644
--- a/src/file.py
+++ b/src/file.py
@@ -1,2 +1,3 @@
 def add(a, b):
+    # fix bug
     return a + b

Test command
pytest test_file.py"""
    validate_qwen_answer(answer)  # Should not raise

def test_validate_qwen_answer_raises_on_missing_section():
    answer = """Assumptions
Some assumptions here

Tests changed
test_file.py

Production files changed
src/file.py

Patch
diff --git a/src/file.py b/src/file.py
index 123..456 100644
--- a/src/file.py
+++ b/src/file.py
@@ -1,2 +1,3 @@
 def add(a, b):
+    # fix bug
     return a + b"""
    with pytest.raises(ValueError, match="Missing section: Test command"):
        validate_qwen_answer(answer)

def test_validate_qwen_answer_raises_if_no_test_mention():
    answer = """Assumptions
Some assumptions here

Tests changed
xxx_file.py

Production files changed
src/file.py

Patch
diff --git a/src/file.py b/src/file.py
index 123..456 100644
--- a/src/file.py
+++ b/src/file.py
@@ -1,2 +1,3 @@
 def add(a, b):
+    # fix bug
     return a + b

Test command
pytest xxx_file.py"""
    answer = answer.replace("test", "xxx").replace("Test", "Xxx")
    with pytest.raises(ValueError, match="Response must mention 'test'"):
        validate_qwen_answer(answer)

def test_run_coder_task_happy_path():
    def mock_call_fn(prompt):
        return """Assumptions
None

Tests changed
test_add.py

Production files changed
src/add.py

Patch
diff --git a/src/add.py b/src/add.py
index 123..456 100644
--- a/src/add.py
+++ b/src/add.py
@@ -1,2 +1,3 @@
 def add(a, b):
+    # fix bug
     return a + b

Test command
pytest test_add.py"""

    result = run_coder_task("Fix add function", "It fails for negatives", mock_call_fn)
    assert "patch" in result
    assert "test_command" in result
    assert "raw_answer" in result
    assert "fix bug" in result["patch"]
    assert "pytest test_add.py" in result["test_command"]
