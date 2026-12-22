"""Login tokens (REST API and security: token login).

A token looks like  "<user id>.<expiry time>.<signature>".
The signature is an HMAC-SHA256 of the first two parts made with SECRET_KEY,
so nobody can change the user id or the expiry without the server noticing.
The token is never stored and never logged.
"""

import hashlib
import hmac
import time


class InvalidTokenError(Exception):
    """The token is missing, changed, badly formed or expired."""


def _sign(secret_key, payload):
    return hmac.new(
        secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()


def create_token(user_id, secret_key, hours, now=None):
    expires_at = int((now or time.time()) + hours * 3600)
    payload = f"{user_id}.{expires_at}"
    return f"{payload}.{_sign(secret_key, payload)}"


def read_token(token, secret_key, now=None):
    """Return the user id inside a valid token, or raise InvalidTokenError."""
    parts = (token or "").split(".")
    if len(parts) != 3:
        raise InvalidTokenError("Badly formed token")
    user_id_text, expires_text, signature = parts
    expected = _sign(secret_key, f"{user_id_text}.{expires_text}")
    # compare_digest takes the same time for any input, so the signature
    # cannot be guessed one character at a time by measuring the reply time.
    if not hmac.compare_digest(signature, expected):
        raise InvalidTokenError("Wrong signature")
    if not (user_id_text.isdigit() and expires_text.isdigit()):
        raise InvalidTokenError("Badly formed token")
    if int(expires_text) < (now or time.time()):
        raise InvalidTokenError("Token expired")
    return int(user_id_text)
