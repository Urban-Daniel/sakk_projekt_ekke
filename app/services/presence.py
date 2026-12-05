"""Jelenlét: online / offline / játékban. WebSocket-kapcsolatból és szívverésből számolódik.

Redis kulcsok: presence:{uid} (TTL, szívverés frissíti), ingame:{uid}.
A WebSocket-szerver a csendes (zombi) kapcsolatokat is lezárja, ha nem jön szívverés.
"""
import logging

from fastapi import WebSocket
from sqlalchemy import select

from ..models import User
from . import social

log = logging.getLogger(__name__)
HEARTBEAT_TTL_S = 45


class PresenceHub:
    def __init__(self, redis, session_factory):
        self.redis = redis
        self.session_factory = session_factory
        self.conns: dict[int, set[WebSocket]] = {}

    async def status(self, uid: int) -> str:
        if await self.redis.exists(f"ingame:{uid}"):
            return "in_game"
        return "online" if await self.redis.exists(f"presence:{uid}") else "offline"

    async def push(self, uid: int, payload: dict) -> None:
        for ws in list(self.conns.get(uid, ())):
            try:
                await ws.send_json(payload)
            except Exception:
                self.conns[uid].discard(ws)

    async def add(self, uid: int, ws: WebSocket) -> None:
        self.conns.setdefault(uid, set()).add(ws)
        await self.heartbeat(uid)
        await self.announce(uid)

    async def heartbeat(self, uid: int) -> None:
        await self.redis.set(f"presence:{uid}", "1", ex=HEARTBEAT_TTL_S)

    async def remove(self, uid: int, ws: WebSocket) -> None:
        self.conns.get(uid, set()).discard(ws)
        if not self.conns.get(uid):
            self.conns.pop(uid, None)
            await self.redis.delete(f"presence:{uid}")
            await self.announce(uid)

    async def set_in_game(self, uids: list[int], flag: bool) -> None:
        for uid in uids:
            if flag:
                await self.redis.set(f"ingame:{uid}", "1", ex=6 * 3600)
            else:
                await self.redis.delete(f"ingame:{uid}")
            await self.announce(uid)

    async def announce(self, uid: int) -> None:
        """A változást valós időben elküldi az összes barátnak."""
        async with self.session_factory() as session:
            username = await session.scalar(select(User.username).where(User.id == uid))
            friends = await social.friend_ids(session, uid)
        payload = {"type": "presence", "user_id": uid, "username": username, "status": await self.status(uid)}
        for fid in friends:
            await self.push(fid, payload)
