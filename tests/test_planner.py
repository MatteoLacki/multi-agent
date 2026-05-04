from unittest.mock import Mock
from agents.planner import plan


def test_returns_list_of_1_to_3_strings():
    client = Mock()
    client.messages.create.return_value = Mock(content=[Mock(text="1. Task one\n2. Task two")])
    result = plan("Do something", client)
    assert isinstance(result, list)
    assert 1 <= len(result) <= 3
    for item in result:
        assert isinstance(item, str)


def test_limits_to_3_items_even_if_more_returned():
    client = Mock()
    client.messages.create.return_value = Mock(
        content=[Mock(text="1. Task one\n2. Task two\n3. Task three\n4. Extra task\n5. Another extra")]
    )
    result = plan("Do something", client)
    assert len(result) == 3
    assert result == ["Task one", "Task two", "Task three"]


def test_strips_leading_numbers_and_dots():
    client = Mock()
    client.messages.create.return_value = Mock(content=[Mock(text="1.  Write code\n2.  Test code\n3.  Deploy code")])
    result = plan("Do something", client)
    assert result == ["Write code", "Test code", "Deploy code"]


def test_handles_single_item_response():
    client = Mock()
    client.messages.create.return_value = Mock(content=[Mock(text="1. Only one task")])
    result = plan("Do something", client)
    assert len(result) == 1
    assert result[0] == "Only one task"
