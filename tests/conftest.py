"""API-tesztek közös környezete: SQLite + fakeredis, valódi Postgres/Redis/Stockfish nélkül."""
import os
import tempfile

# A beállításokat az app importálása ELŐTT kell megadni.
_DB = os.path.join(tempfile.gettempdir(), "chess_test.db")
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_DB}"
os.environ["JWT_SECRET"] = "teszt-titok"
os.environ["ANTHROPIC_API_KEY"] = ""

import fakeredis.aioredis  # noqa: E402
import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402


class FakePool:
    """Stockfish helyett: az API-tesztek nem számoltatnak motorral."""

    async def play(self, board, level):
        raise RuntimeError("a teszt nem használ motort")

    async def analyse(self, board, depth, multipv=1):
        raise RuntimeError("a teszt nem használ motort")


@pytest_asyncio.fixture
async def env():
    from app.db import Base, SessionLocal, engine
    from app.main import app
    from app.services.game_manager import GameManager
    from app.services.presence import PresenceHub
    from app.services.results import make_finisher

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    hub = PresenceHub(redis, SessionLocal)
    queued: list[str] = []

    async def enqueue(game_id: str):
        queued.append(game_id)

    manager = GameManager(SessionLocal, FakePool(), hub, make_finisher(SessionLocal, enqueue))
    app.state.redis, app.state.hub, app.state.manager, app.state.engine_pool = redis, hub, manager, FakePool()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield type("Env", (), {"client": client, "redis": redis, "hub": hub, "manager": manager,
                               "session": SessionLocal, "queued": queued})
    await redis.aclose()


async def register(env, name: str, password: str = "jelszo-12345") -> dict:
    """Regisztrál, és visszaadja: {headers, id, name, tokens}."""
    r = await env.client.post("/api/auth/register", json={"username": name, "password": password})
    assert r.status_code == 201, r.text
    tokens = r.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    me = (await env.client.get("/api/auth/me", headers=headers)).json()
    return {"headers": headers, "id": me["id"], "name": name, "tokens": tokens}


async def set_online(env, user: dict):
    await env.redis.set(f"presence:{user['id']}", "1", ex=60)
