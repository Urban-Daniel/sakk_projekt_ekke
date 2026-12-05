import logging
from contextlib import asynccontextmanager

import redis.asyncio as aioredis
from fastapi import FastAPI

from .config import settings
from .db import Base, SessionLocal, engine
from .logging_setup import setup_logging
from .routers import auth, friends, games, leaderboard, users, ws
from .services.engine import EnginePool
from .services.game_manager import GameManager
from .services.presence import PresenceHub
from .services.queue import enqueue_analysis
from .services.results import make_finisher

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    if settings.auto_create_tables:  # csak fejlesztéshez; élesben: alembic upgrade head
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    app.state.redis = aioredis.from_url(settings.redis_url, decode_responses=True)
    app.state.engine_pool = EnginePool()
    await app.state.engine_pool.start()
    app.state.hub = PresenceHub(app.state.redis, SessionLocal)
    app.state.manager = GameManager(SessionLocal, app.state.engine_pool, app.state.hub,
                                    make_finisher(SessionLocal, enqueue_analysis))
    log.info("Alkalmazás elindult")
    yield
    await app.state.engine_pool.stop()
    await app.state.redis.aclose()
    await engine.dispose()


app = FastAPI(title="Sakkalkalmazás", lifespan=lifespan, docs_url="/api/docs", openapi_url="/api/openapi.json")
for r in (auth.router, users.router, friends.router, games.router, leaderboard.router):
    app.include_router(r, prefix="/api")
app.include_router(ws.router)


@app.get("/api/healthz")
async def healthz():
    return {"ok": True}
