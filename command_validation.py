"""
Heuristic validation for CLI command input before shell execution.

Does not validate full Bash grammar. Rejects obviously malformed input only.
"""

import re

MAX_COMMAND_LENGTH = 8192

_OPERATOR_ADJACENT = re.compile(r'(&&|\|\|)\s*(&&|\|\|)')


def _has_unclosed_quote(command: str) -> str | None:
    """Return error message if quotes appear unclosed, else None."""
    in_single = False
    in_double = False
    escape_next = False

    for ch in command:
        if escape_next:
            escape_next = False
            continue
        if in_double:
            if ch == '\\':
                escape_next = True
            elif ch == '"':
                in_double = False
            continue
        if in_single:
            if ch == "'":
                in_single = False
            continue
        if ch == '\\':
            escape_next = True
            continue
        if ch == "'":
            in_single = True
        elif ch == '"':
            in_double = True

    if in_double:
        return 'Unclosed double quote in command'
    if in_single:
        return 'Unclosed single quote in command'
    return None


def _check_operators(command: str) -> str | None:
    normalized = re.sub(r'\s+', ' ', command.strip())
    if not normalized:
        return 'Command cannot be empty'

    if normalized.startswith(('&&', '||')):
        return 'Command cannot start with && or ||'

    if _OPERATOR_ADJACENT.search(normalized):
        return 'Invalid && or || operator chain in command'

    if normalized.endswith(('&&', '||')):
        return 'Command cannot end with && or ||'

    return None


def _check_control_chars(command: str) -> str | None:
    for ch in command:
        code = ord(ch)
        if code == 0:
            return 'Command cannot contain null bytes'
        if code < 32 and ch not in '\n\t':
            return 'Command contains invalid control characters'
    return None


def validate_command_input(command) -> tuple[bool, str | None]:
    """
    Return (True, None) if command passes heuristic checks, else (False, error message).
    Expects a str; callers should reject non-string types before invoking.
    """
    if not isinstance(command, str):
        return False, 'Command must be a string'

    command = command.replace('\r', '')

    if not command.strip():
        return False, 'Command cannot be empty'

    if len(command) > MAX_COMMAND_LENGTH:
        return False, f'Command exceeds maximum length of {MAX_COMMAND_LENGTH} characters'

    control_error = _check_control_chars(command)
    if control_error:
        return False, control_error

    quote_error = _has_unclosed_quote(command)
    if quote_error:
        return False, quote_error

    operator_error = _check_operators(command)
    if operator_error:
        return False, operator_error

    return True, None
