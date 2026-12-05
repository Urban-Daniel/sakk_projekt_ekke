"""Arq háttérmunkás: a játékvégi elemzés nem blokkolja a játékot."""
import logging

from sqlalchemy import select

from .config import settings
from .db import SessionLocal
from .logging_setup import setup_logging
from .models import Analysis, Game
from .services.analysis import run_analysis
from .services.engine import EnginePool
from .services.queue import redis_settings

log = logging.getLogger(__name__)


async def startup(ctx):
    setup_logging()
    ctx["pool"] = EnginePool(size=1)
    await ctx["pool"].start()


async def shutdown(ctx):
    await ctx["pool"].stop()


async def analyze_game_task(ctx, game_id: str):
    async with SessionLocal() as session:
        analysis = await session.scalar(select(Analysis).where(Analysis.game_id == game_id))
        game = await session.get(Game, game_id)
        if not analysis or not game or analysis.status == "done":
            return  # idempotens: kész elemzést nem számolunk újra
        analysis.status = "running"
        await session.commit()
        try:
            analysis.result = await run_analysis(ctx["pool"], list(game.moves))
            analysis.status = "done"
        except Exception as exc:
            log.exception("Elemzési hiba (game=%s)", game_id)
            analysis.status, analysis.error = "failed", type(exc).__name__
        await session.commit()


class WorkerSettings:
    functions = [analyze_game_task]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = redis_settings()
    job_timeout = 300
    max_tries = 2
