from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from .db import get_session
from .models import User
from .security import decode_access_token

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    session: AsyncSession = Depends(get_session),
) -> User:
    user_id = decode_access_token(creds.credentials) if creds else None
    user = await session.get(User, user_id) if user_id else None
    if not user:
        raise HTTPException(401, "Érvénytelen vagy lejárt token.")
    return user


def get_redis(request: Request):
    return request.app.state.redis


def get_manager(request: Request):
    return request.app.state.manager


def get_hub(request: Request):
    return request.app.state.hub


def get_pool(request: Request):
    return request.app.state.engine_pool
