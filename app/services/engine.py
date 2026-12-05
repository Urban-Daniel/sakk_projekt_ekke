"""Stockfish-folyamatkészlet (UCI, külön folyamatok, időkorlát).

A motor soha nem a WebSocket-kiszolgáló szálán számol: minden hívás awaitelhető,
a párhuzamos kérések sorban várnak egy szabad motorpéldányra.
"""
import asyncio
import logging
from contextlib import asynccontextmanager

import chess
import chess.engine

from ..config import settings
from .bots import BotLevel

log = logging.getLogger(__name__)


class EnginePool:
    def __init__(self, size: int | None = None, path: str | None = None):
        self.size = size or settings.engine_pool_size
        self.path = path or settings.stockfish_path
        self._free: asyncio.Queue = asyncio.Queue()

    async def start(self) -> None:
        for _ in range(self.size):
            await self._free.put(await self._spawn())

    async def _spawn(self):
        _, engine = await chess.engine.popen_uci(self.path)
        return engine

    async def stop(self) -> None:
        while not self._free.empty():
            engine = self._free.get_nowait()
            try:
                await engine.quit()
            except Exception:
                pass

    @asynccontextmanager
    async def _acquire(self):
        engine = await self._free.get()
        try:
            yield engine
        except Exception:
            # Lefagyott vagy összeomlott motor: cseréljük újra, hogy a készlet ne fogyjon el.
            log.exception("Motorhiba, a példány újraindítása")
            try:
                await engine.quit()
            except Exception:
                engine.close()
            engine = await self._spawn()
            raise
        finally:
            self._free.put_nowait(engine)

    async def play(self, board: chess.Board, level: BotLevel) -> chess.Move:
        timeout = level.movetime_ms / 1000
        async with self._acquire() as engine:
            options = {"Skill Level": level.skill_level, "UCI_LimitStrength": level.uci_elo is not None}
            if level.uci_elo is not None:
                options["UCI_Elo"] = level.uci_elo
            await engine.configure(options)
            limit = chess.engine.Limit(depth=level.depth, time=timeout)
            result = await asyncio.wait_for(engine.play(board, limit), timeout + settings.engine_timeout_s)
            return result.move

    async def analyse(self, board: chess.Board, depth: int, multipv: int = 1) -> dict:
        """Teljes erősségű elemzés. Visszaadja az első (legjobb) variáns infóját."""
        async with self._acquire() as engine:
            await engine.configure({"UCI_LimitStrength": False, "Skill Level": 20})
            limit = chess.engine.Limit(depth=depth, time=settings.engine_timeout_s)
            info = await asyncio.wait_for(engine.analyse(board, limit, multipv=multipv),
                                          settings.engine_timeout_s + 5)
            return info[0] if isinstance(info, list) else info
