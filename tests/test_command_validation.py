import pytest

from command_validation import MAX_COMMAND_LENGTH, validate_command_input


VALID_COMMANDS = [
    "echo hi",
    'echo "ok"',
    "echo 'ok'",
    "echo 'single \" inside'",
    "echo \"double ' inside'\"",
    "echo hi; echo bye",
    "echo hi;",
    "cd src && npm test",
    "ls || echo failed",
    "ls | head",
    "echo hello && echo world",
    "echo hello &&\necho world",
    "echo hello\necho world",
    'echo \\"test\\"',
    "printf '%s\\n' \"hello\"",
]

INVALID_COMMANDS = [
    ("", "empty"),
    ("   ", "empty"),
    ('echo "test', "quote"),
    ("echo 'test", "quote"),
    ("&&&& invalid", "operator"),
    ("&& invalid", "operator"),
    ("echo hi &&", "operator"),
    ("echo hi ||", "operator"),
    ("echo hello &&\n", "operator"),
    ("a\x00b", "null"),
    ("a\x01b", "control"),
    ("a" * (MAX_COMMAND_LENGTH + 1), "length"),
]


@pytest.mark.parametrize("command", VALID_COMMANDS)
def test_validate_accepts_valid_commands(command):
    valid, error = validate_command_input(command)
    assert valid is True
    assert error is None


def _error_matches_keyword(error: str, keyword: str, command: str) -> bool:
    err = error.lower()
    if keyword == "operator":
        return "&&" in error or "||" in error or "operator" in err or "chain" in err
    if keyword == "quote":
        return "quote" in err
    if keyword == "empty":
        return "empty" in err
    if keyword == "null":
        return "null" in err
    if keyword == "control":
        return "control" in err
    if keyword == "length":
        return "length" in err or len(command) > MAX_COMMAND_LENGTH
    return keyword in err


@pytest.mark.parametrize("command,keyword", INVALID_COMMANDS)
def test_validate_rejects_invalid_commands(command, keyword):
    valid, error = validate_command_input(command)
    assert valid is False
    assert error is not None
    assert _error_matches_keyword(error, keyword, command)


def test_validate_rejects_non_string():
    valid, error = validate_command_input(123)
    assert valid is False
    assert "string" in error.lower()


def test_exec_rejects_invalid_command(client):
    response = client.post(
        "/api/exec",
        json={"command": "&&&& invalid"},
    )
    assert response.status_code == 400
    data = response.get_json()
    assert data["success"] is False
    assert "&&" in data["error"] or "operator" in data["error"].lower()


def test_exec_rejects_non_string_command(client):
    response = client.post(
        "/api/exec",
        json={"command": 123},
    )
    assert response.status_code == 400
    data = response.get_json()
    assert data["success"] is False
    assert "string" in data["error"].lower()
