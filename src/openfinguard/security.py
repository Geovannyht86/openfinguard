"""Security helpers: credential redaction and safe error messages."""

from __future__ import annotations

import re
from collections.abc import Iterable

_REDACTED = "***"

# postgresql://user:secret@host/db  ->  postgresql://user:***@host/db
_URL_PASSWORD = re.compile(
    r"(?P<prefix>[a-zA-Z][a-zA-Z0-9+.-]*://[^:/@\s]*:)\S*(?=@)"
)  # up to the last "@"
# password=secret  /  password='se cret'  (libpq keyword/value DSN and similar)
_KV_SECRET = re.compile(
    r"(?P<key>\b(?:password|passwd|pwd|secret|token|api[_-]?key|sslpassword)\s*=\s*)"
    r"(?P<value>'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"|\S+)",
    re.IGNORECASE,
)
_MAX_ERROR_LENGTH = 500


def redact(text: str, secrets: Iterable[str] = ()) -> str:
    """Remove passwords and tokens from connection strings or messages.

    ``secrets`` are known secret values to remove wherever they appear.
    """
    for secret in sorted(secrets, key=len, reverse=True):
        text = text.replace(secret, _REDACTED)
    text = _URL_PASSWORD.sub(lambda m: m.group("prefix") + _REDACTED, text)
    return _KV_SECRET.sub(lambda m: m.group("key") + _REDACTED, text)


def safe_error_message(exc: BaseException, secrets: Iterable[str] = ()) -> str:
    """A short, redacted, single-line description of ``exc`` for reports."""
    message = " ".join(str(exc).split()) or exc.__class__.__name__
    message = redact(message, secrets)
    if len(message) > _MAX_ERROR_LENGTH:
        message = message[: _MAX_ERROR_LENGTH - 3] + "..."
    return f"{exc.__class__.__name__}: {message}"


_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]{0,62}$")


def is_safe_identifier(name: str) -> bool:
    """True for a plain SQL identifier (no quoting, dots, spaces or punctuation)."""
    return bool(_IDENTIFIER.fullmatch(name))
