from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import time
from dataclasses import dataclass

from app.config import settings

try:
    from argon2 import PasswordHasher
    from argon2.exceptions import VerifyMismatchError
except ImportError:  # pragma: no cover - exercised only without optional dependency
    PasswordHasher = None
    VerifyMismatchError = Exception


_argon2 = PasswordHasher() if PasswordHasher else None


def hash_password(password: str) -> str:
    if _argon2:
        return _argon2.hash(password)

    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)
    return "pbkdf2_sha256$600000$%s$%s" % (
        base64.b64encode(salt).decode(),
        base64.b64encode(digest).decode(),
    )


def verify_password(password: str, password_hash: str) -> bool:
    if password_hash.startswith("$argon2") and _argon2:
        try:
            return _argon2.verify(password_hash, password)
        except VerifyMismatchError:
            return False

    if password_hash.startswith("pbkdf2_sha256$"):
        _, iterations, salt_b64, digest_b64 = password_hash.split("$", 3)
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, int(iterations))
        return hmac.compare_digest(actual, expected)

    return False


def token_hash(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode()).hexdigest()


def new_public_token() -> str:
    return secrets.token_urlsafe(32)


def _sign(payload: str) -> str:
    digest = hmac.new(settings.secret_key.encode(), payload.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


def create_session_token(user_id: int) -> str:
    issued_at = int(time.time())
    payload = f"{user_id}.{issued_at}"
    return f"{payload}.{_sign(payload)}"


@dataclass(frozen=True)
class SessionIdentity:
    user_id: int
    issued_at: int


def verify_session_token(session_token: str | None) -> SessionIdentity | None:
    if not session_token:
        return None

    parts = session_token.split(".")
    if len(parts) != 3:
        return None

    user_id_raw, issued_at_raw, signature = parts
    payload = f"{user_id_raw}.{issued_at_raw}"
    if not hmac.compare_digest(_sign(payload), signature):
        return None

    issued_at = int(issued_at_raw)
    if int(time.time()) - issued_at > settings.session_max_age_seconds:
        return None

    return SessionIdentity(user_id=int(user_id_raw), issued_at=issued_at)

