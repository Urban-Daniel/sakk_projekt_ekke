"""Sikertelen bejelentkezések korlátozása Redisben (felhasználónév és IP szerint)."""
from .config import settings


def _keys(username: str, ip: str) -> list[str]:
    return [f"loginfail:u:{username.lower()}", f"loginfail:ip:{ip}"]


async def is_locked(redis, username: str, ip: str) -> bool:
    for key in _keys(username, ip):
        value = await redis.get(key)
        limit = settings.login_max_failures * (4 if ":ip:" in key else 1)  # IP-nél tágabb keret (NAT)
        if value and int(value) >= limit:
            return True
    return False


async def register_failure(redis, username: str, ip: str) -> None:
    for key in _keys(username, ip):
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, settings.login_lock_seconds)


async def clear_failures(redis, username: str) -> None:
    await redis.delete(f"loginfail:u:{username.lower()}")
