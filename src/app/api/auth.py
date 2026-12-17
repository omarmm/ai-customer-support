"""Minimal signed bearer tokens for end customers.

Deliberately small: HMAC-SHA256 over ``{sub, exp}``. It authenticates a
backend-issued identity; it is NOT a user-management system. Production should
put a real identity provider in front and keep only ``verify_token``'s contract
(token -> customer_id).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

PREFIX = "v1"


class InvalidToken(Exception):
    """The bearer token is malformed, forged, or expired."""


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(secret: str, body: str) -> str:
    return _b64(hmac.new(secret.encode(), f"{PREFIX}.{body}".encode(), hashlib.sha256).digest())


def issue_token(customer_id: int, secret: str, ttl_seconds: int, *, now: float | None = None) -> str:
    if isinstance(customer_id, bool) or not isinstance(customer_id, int) or customer_id <= 0:
        raise ValueError("customer_id must be a positive integer")
    issued = time.time() if now is None else now
    body = _b64(json.dumps({"sub": customer_id, "exp": int(issued + ttl_seconds)}).encode())
    return f"{PREFIX}.{body}.{_sign(secret, body)}"


def verify_token(token: str, secret: str, *, now: float | None = None) -> int:
    try:
        prefix, body, signature = token.split(".")
        if prefix != PREFIX or not hmac.compare_digest(signature, _sign(secret, body)):
            raise InvalidToken("bad signature")
        claims = json.loads(_unb64(body))
        customer_id, expires = claims["sub"], claims["exp"]
    except InvalidToken:
        raise
    except Exception as exc:
        raise InvalidToken("malformed token") from exc

    if isinstance(customer_id, bool) or not isinstance(customer_id, int) or customer_id <= 0:
        raise InvalidToken("bad subject")
    if not isinstance(expires, int) or (time.time() if now is None else now) >= expires:
        raise InvalidToken("expired")
    return customer_id
