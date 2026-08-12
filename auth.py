import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Header, HTTPException
from telegram import Bot

import database


CODE_TTL_MINUTES = 10
SESSION_TTL_DAYS = 30
MAX_ATTEMPTS = 5


def _secret() -> bytes:
    value = os.getenv("AUTH_SECRET", "").strip()
    if len(value) < 32:
        raise RuntimeError("AUTH_SECRET must contain at least 32 characters")
    return value.encode()


def hash_code(user_id: int, code: str) -> str:
    return hmac.new(_secret(), f"{user_id}:{code}".encode(), hashlib.sha256).hexdigest()


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def request_login_code(user_id: int) -> None:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN is required to deliver login codes")
    existing = database.get_auth_code(user_id)
    if existing is not None:
        created_at = datetime.fromisoformat(str(existing["created_at"]))
        if datetime.now(timezone.utc) - created_at < timedelta(seconds=60):
            raise ValueError("Please wait before requesting another code")
    code = f"{secrets.randbelow(1_000_000):06d}"
    expires_at = (datetime.now(timezone.utc) + timedelta(minutes=CODE_TTL_MINUTES)).isoformat()
    database.save_auth_code(user_id, hash_code(user_id, code), expires_at)
    try:
        async with Bot(token=token) as bot:
            await bot.send_message(
                chat_id=user_id,
                text=(
                    f"🔐 ServiGo нэвтрэх код: {code}\n\n"
                    f"Код {CODE_TTL_MINUTES} минут хүчинтэй. Хэнд ч бүү дамжуул."
                ),
            )
    except Exception:
        database.delete_auth_code(user_id)
        raise


def verify_login_code(user_id: int, code: str) -> tuple[str, str]:
    row = database.get_auth_code(user_id)
    now = datetime.now(timezone.utc)
    if row is None:
        raise ValueError("Login code not requested")
    expires_at = datetime.fromisoformat(str(row["expires_at"]))
    if expires_at <= now:
        database.delete_auth_code(user_id)
        raise ValueError("Login code expired")
    if int(row["attempts"]) >= MAX_ATTEMPTS:
        database.delete_auth_code(user_id)
        raise ValueError("Too many attempts")
    if not hmac.compare_digest(str(row["code_hash"]), hash_code(user_id, code)):
        database.increment_auth_attempts(user_id)
        raise ValueError("Invalid login code")

    database.delete_auth_code(user_id)
    token = secrets.token_urlsafe(32)
    session_expires = now + timedelta(days=SESSION_TTL_DAYS)
    database.create_session(hash_token(token), user_id, session_expires.isoformat())
    return token, session_expires.isoformat()


def authenticated_user(authorization: str | None = Header(default=None)) -> int:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required")
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required")
    row = database.get_session(hash_token(token))
    if row is None:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    return int(row["user_id"])


def logout_session(authorization: str | None) -> None:
    if authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ").strip()
        if token:
            database.delete_session(hash_token(token))
