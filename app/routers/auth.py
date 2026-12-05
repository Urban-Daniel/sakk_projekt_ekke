from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import ratelimit
from ..config import settings
from ..db import get_session
from ..deps import get_current_user, get_redis
from ..models import RefreshToken, User
from ..security import (create_access_token, hash_password, hash_refresh_token,
                        new_refresh_token, verify_password)

router = APIRouter(prefix="/auth", tags=["auth"])

# Fix hash a felhasználónév-kitalálás időzítéses támadás ellen (nem létező felhasználónál is hash-ellenőrzés fut).
_DUMMY_HASH = hash_password("dummy-password-for-timing")


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=24, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=8, max_length=128)


class RefreshBody(BaseModel):
    refresh_token: str


async def _issue_tokens(session: AsyncSession, user: User) -> dict:
    raw, token_hash = new_refresh_token()
    session.add(RefreshToken(user_id=user.id, token_hash=token_hash,
                             expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_ttl_days)))
    await session.commit()
    return {"access_token": create_access_token(user.id), "refresh_token": raw, "token_type": "bearer"}


@router.post("/register", status_code=201)
async def register(body: Credentials, session: AsyncSession = Depends(get_session)):
    exists = await session.scalar(select(User.id).where(func.lower(User.username) == body.username.lower()))
    if exists:
        raise HTTPException(409, "Ez a felhasználónév már foglalt.")
    user = User(username=body.username, password_hash=hash_password(body.password))
    session.add(user)
    await session.flush()
    return await _issue_tokens(session, user)


@router.post("/login")
async def login(body: Credentials, request: Request, session: AsyncSession = Depends(get_session),
                redis=Depends(get_redis)):
    ip = request.client.host if request.client else "unknown"
    if await ratelimit.is_locked(redis, body.username, ip):
        raise HTTPException(429, "Túl sok sikertelen próbálkozás, próbáld újra később.")
    user = await session.scalar(select(User).where(func.lower(User.username) == body.username.lower()))
    ok = verify_password(user.password_hash if user else _DUMMY_HASH, body.password)
    if not (user and ok):
        await ratelimit.register_failure(redis, body.username, ip)
        raise HTTPException(401, "Hibás felhasználónév vagy jelszó.")
    await ratelimit.clear_failures(redis, body.username)
    return await _issue_tokens(session, user)


@router.post("/refresh")
async def refresh(body: RefreshBody, session: AsyncSession = Depends(get_session)):
    """Rotáló refresh token: a régi érvénytelenné válik, újat kap a kliens."""
    row = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(body.refresh_token)))
    expires = row.expires_at.replace(tzinfo=timezone.utc) if row and row.expires_at.tzinfo is None else (row.expires_at if row else None)
    if not row or row.revoked or expires < datetime.now(timezone.utc):
        raise HTTPException(401, "Érvénytelen vagy lejárt refresh token.")
    row.revoked = True
    user = await session.get(User, row.user_id)
    return await _issue_tokens(session, user)


@router.post("/logout", status_code=204)
async def logout(body: RefreshBody, session: AsyncSession = Depends(get_session)):
    row = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(body.refresh_token)))
    if row:
        row.revoked = True
        await session.commit()


@router.get("/me")
async def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "username": user.username}
