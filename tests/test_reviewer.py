from unittest.mock import Mock
from agents.reviewer import review


def test_review_returns_non_empty_string():
    client = Mock()
    client.messages.create.return_value = Mock(content=[Mock(text="APPROVED")])
    result = review("task", "patch", True, [], client)
    assert isinstance(result, str)
    assert len(result) > 0


def test_review_sends_correct_message_to_claude():
    client = Mock()
    client.messages.create.return_value = Mock(content=[Mock(text="APPROVED")])
    task = "Fix bug in login"
    patch = "diff --git a/login.py b/login.py\nindex 123..456 100644\n--- a/login.py\n+++ b/login.py\n@@ -1,5 +1,5 @@\n def login():\n-    return False\n+    return True"
    review(task, patch, False, ["test_login_failure", "test_user_not_found"], client)
    call_args = client.messages.create.call_args
    assert call_args[1]["model"] == "claude-sonnet-4-6"
    user_content = call_args[1]["messages"][0]["content"]
    assert task in user_content
    assert patch[:2000] in user_content
    assert "False" in user_content
    assert "test_login_failure" in user_content


def test_review_uses_injected_client():
    client = Mock()
    client.messages.create.return_value = Mock(content=[Mock(text="APPROVED")])
    review("task", "patch", True, [], client)
    client.messages.create.assert_called_once()
