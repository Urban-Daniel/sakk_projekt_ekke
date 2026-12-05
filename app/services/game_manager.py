"""Játékszoba és szobakezelő. A szerver a játékállapot egyetlen igazságforrása.

Egy GameRoom kezeli: lépésvalidálás (python-chess), szerveroldali óra, döntetlenajánlat,
feladás, bot lépései, a kapcsolat megszakadása utáni türelmi idő.
Korlát: a szobák egyetlen szerverpéldány memóriájában élnek (a lépések viszont minden
lépés után az adatbázisba kerülnek, így újraindítás után a játszma folytatható).
"""
import asyncio
import logging
import time

import chess
from fastapi import WebSocket
from sqlalchemy import select

from ..config import settings
from ..models import Game
from .bots import BotLevel, get_level
from .clock import BLACK, WHITE, Clock, other

log = logging.getLogger(__name__)


async def _noop(*_a, **_k):
    return None


class GameRoom:
    def __init__(self, game_id: str, white_id: int | None, black_id: int | None, bot_level: BotLevel | None,
                 base_seconds: int = 0, inc_seconds: int = 0, moves: list[str] | None = None,
                 white_ms: int | None = None, black_ms: int | None = None,
                 engine_pool=None, on_move=_noop, on_finish=_noop, on_busy=_noop, grace_s: float | None = None):
        self.id = game_id
        self.white_id, self.black_id, self.bot_level = white_id, black_id, bot_level
        self.board = chess.Board()
        self.moves: list[str] = []
        for uci in moves or []:
            self.board.push_uci(uci)
            self.moves.append(uci)
        self.clock: Clock | None = None
        if base_seconds > 0:
            self.clock = Clock(base_seconds * 1000, inc_seconds * 1000)
            if white_ms is not None and black_ms is not None:
                self.clock.remaining = {WHITE: white_ms, BLACK: black_ms}
            if len(self.moves) >= 2:
                self.clock.start(WHITE if self.board.turn else BLACK, time.monotonic())
        self.status = "active"
        self.result: str | None = None
        self.reason: str | None = None
        self.draw_offer_by: str | None = None
        self.sockets: dict[int, set[WebSocket]] = {}
        self.lock = asyncio.Lock()
        self.pool, self.on_move, self.on_finish, self.on_busy = engine_pool, on_move, on_finish, on_busy
        self.grace_s = settings.reconnect_grace_s if grace_s is None else grace_s
        self._flag_task: asyncio.Task | None = None
        self._grace_tasks: dict[int, asyncio.Task] = {}

    # ---- segédek ----
    def humans(self) -> list[int]:
        return [u for u in (self.white_id, self.black_id) if u is not None]

    def color_of(self, uid: int) -> str | None:
        if uid == self.white_id:
            return WHITE
        return BLACK if uid == self.black_id else None

    def turn_color(self) -> str:
        return WHITE if self.board.turn == chess.WHITE else BLACK

    def snapshot(self) -> dict:
        now = time.monotonic()
        clock = None
        if self.clock:
            clock = {"white_ms": max(0, self.clock.remaining_now(WHITE, now)),
                     "black_ms": max(0, self.clock.remaining_now(BLACK, now)),
                     "running": self.clock.running and self.status == "active", "inc_ms": self.clock.inc_ms}
        return {"type": "state", "game_id": self.id, "fen": self.board.fen(), "moves": list(self.moves),
                "turn": self.turn_color(), "status": self.status, "result": self.result, "reason": self.reason,
                "white_id": self.white_id, "black_id": self.black_id,
                "bot_level": self.bot_level.key if self.bot_level else None,
                "check": self.board.is_check(), "clock": clock, "draw_offer_by": self.draw_offer_by}

    async def _send(self, ws: WebSocket, payload: dict) -> None:
        try:
            await ws.send_json(payload)
        except Exception:
            for socks in self.sockets.values():
                socks.discard(ws)

    async def broadcast(self, payload: dict | None = None) -> None:
        payload = payload or self.snapshot()
        for socks in list(self.sockets.values()):
            for ws in list(socks):
                await self._send(ws, payload)

    async def _error(self, uid: int, message: str) -> None:
        for ws in list(self.sockets.get(uid, ())):
            await self._send(ws, {"type": "error", "message": message})

    # ---- kapcsolat ----
    async def connect(self, uid: int, ws: WebSocket) -> None:
        self.sockets.setdefault(uid, set()).add(ws)
        task = self._grace_tasks.pop(uid, None)
        if task:
            task.cancel()
        await self._send(ws, self.snapshot())
        if self.status == "active" and self.bot_level and self.board.turn != (self.white_id == uid) \
                and self.color_of(uid):
            asyncio.create_task(self._bot_move())  # újraindítás után a bot lépése folytatódik

    async def disconnect(self, uid: int, ws: WebSocket) -> None:
        self.sockets.get(uid, set()).discard(ws)
        if not self.sockets.get(uid) and self.status == "active" and self.color_of(uid):
            self._grace_tasks[uid] = asyncio.create_task(self._grace(uid))

    async def _grace(self, uid: int) -> None:
        await asyncio.sleep(self.grace_s)
        if self.sockets.get(uid):
            return
        async with self.lock:
            if self.status == "active":
                loser = self.color_of(uid)
                await self._finish("0-1" if loser == WHITE else "1-0", "disconnect_timeout")

    # ---- üzenetkezelés ----
    async def handle(self, uid: int, msg: dict) -> None:
        kind = msg.get("type")
        if kind == "move":
            await self.handle_move(uid, str(msg.get("uci", "")))
        elif kind == "resign":
            await self.resign(uid)
        elif kind == "offer_draw":
            await self.offer_draw(uid)
        elif kind == "accept_draw":
            await self.accept_draw(uid)
        elif kind == "decline_draw":
            await self.decline_draw(uid)
        elif kind == "sync":
            await self.broadcast()
        elif kind != "ping":
            await self._error(uid, "Ismeretlen üzenet.")

    async def handle_move(self, uid: int, uci: str) -> None:
        async with self.lock:
            color = self.color_of(uid)
            if self.status != "active":
                return await self._error(uid, "A játszma véget ért.")
            if color is None:
                return await self._error(uid, "Nem vagy játékos ebben a játszmában.")
            if color != self.turn_color():
                return await self._error(uid, "Nem te következel.")
            try:
                move = chess.Move.from_uci(uci)
            except ValueError:
                return await self._error(uid, "Érvénytelen lépésformátum.")
            if move not in self.board.legal_moves:
                await self._error(uid, "Szabálytalan lépés.")
                return await self._send_to(uid, self.snapshot())  # a kliens táblája visszaáll
            if self.clock and self.clock.running and self.clock.remaining_now(color, time.monotonic()) <= 0:
                return await self._timeout(color)
            await self._apply(move, color)
        if self.status == "active" and self.bot_level and self.turn_color() != self._human_color():
            asyncio.create_task(self._bot_move())

    async def _send_to(self, uid: int, payload: dict) -> None:
        for ws in list(self.sockets.get(uid, ())):
            await self._send(ws, payload)

    def _human_color(self) -> str | None:
        if not self.bot_level:
            return None
        return WHITE if self.white_id is not None else BLACK

    async def _apply(self, move: chess.Move, mover: str) -> None:
        """Lépés végrehajtása. A hívó tartja a zárat."""
        self.board.push(move)
        self.moves.append(move.uci())
        self.draw_offer_by = None
        now = time.monotonic()
        if self.clock:
            if len(self.moves) == 2:
                self.clock.start(WHITE, now)  # az óra az első teljes lépéspár után indul
            else:
                self.clock.press(mover, now)
        await self.on_move(self)
        outcome = self.board.outcome(claim_draw=True)
        if outcome:
            await self._finish(outcome.result(), outcome.termination.name.lower())
        else:
            await self.broadcast()
            self._schedule_flag()

    async def _bot_move(self) -> None:
        n = len(self.moves)
        try:
            move = await self.pool.play(self.board.copy(), self.bot_level)
        except Exception:
            log.exception("A bot nem tudott lépni")
            return
        async with self.lock:
            if self.status == "active" and len(self.moves) == n and move in self.board.legal_moves:
                await self._apply(move, self.turn_color())

    # ---- óra ----
    def _schedule_flag(self) -> None:
        if self._flag_task:
            self._flag_task.cancel()
        if self.clock and self.clock.running:
            left = max(0, self.clock.remaining_now(self.clock.turn, time.monotonic())) / 1000
            self._flag_task = asyncio.create_task(self._flag_after(left + 0.05))

    async def _flag_after(self, delay: float) -> None:
        await asyncio.sleep(delay)
        async with self.lock:
            if self.status == "active" and self.clock:
                flagged = self.clock.flagged(time.monotonic())
                if flagged:
                    await self._timeout(flagged)

    async def _timeout(self, loser: str) -> None:
        winner = other(loser)
        if self.board.has_insufficient_material(chess.WHITE if winner == WHITE else chess.BLACK):
            return await self._finish("1/2-1/2", "timeout_vs_insufficient_material")
        await self._finish("1-0" if winner == WHITE else "0-1", "timeout")

    # ---- feladás, döntetlen ----
    async def resign(self, uid: int) -> None:
        async with self.lock:
            color = self.color_of(uid)
            if self.status == "active" and color:
                await self._finish("0-1" if color == WHITE else "1-0", "resign")

    async def offer_draw(self, uid: int) -> None:
        async with self.lock:
            color = self.color_of(uid)
            if self.status != "active" or not color:
                return
            if self.bot_level:
                return await self._error(uid, "A bot nem fogad el döntetlent.")
            self.draw_offer_by = color
            await self.broadcast()

    async def accept_draw(self, uid: int) -> None:
        async with self.lock:
            color = self.color_of(uid)
            if self.status == "active" and color and self.draw_offer_by == other(color):
                await self._finish("1/2-1/2", "agreement")

    async def decline_draw(self, uid: int) -> None:
        async with self.lock:
            color = self.color_of(uid)
            if self.status == "active" and color and self.draw_offer_by == other(color):
                self.draw_offer_by = None
                await self.broadcast()

    # ---- vége ----
    async def _finish(self, result: str, reason: str) -> None:
        if self.status == "finished":
            return
        self.status, self.result, self.reason = "finished", result, reason
        current = asyncio.current_task()
        for task in [self._flag_task, *self._grace_tasks.values()]:
            if task and task is not current:  # a lezárást éppen futtató feladat nem szakíthatja meg magát
                task.cancel()
        await self.broadcast()
        await self.on_finish(self)
        await self.on_busy(self.humans(), False)


class GameManager:
    def __init__(self, session_factory, engine_pool, hub, finisher):
        self.session_factory, self.pool, self.hub, self.finisher = session_factory, engine_pool, hub, finisher
        self.rooms: dict[str, GameRoom] = {}

    async def get_room(self, game_id: str) -> GameRoom | None:
        room = self.rooms.get(game_id)
        if room:
            return room
        async with self.session_factory() as session:
            game = await session.scalar(select(Game).where(Game.id == game_id))
        if not game or game.status != "active":
            return None
        room = GameRoom(game.id, game.white_id, game.black_id, get_level(game.bot_level), game.base_seconds,
                        game.inc_seconds, game.moves or [], game.white_ms, game.black_ms,
                        engine_pool=self.pool, on_move=self._persist_move, on_finish=self._on_finish,
                        on_busy=self.hub.set_in_game)
        self.rooms[game_id] = room
        await self.hub.set_in_game(room.humans(), True)
        return room

    async def start(self, game_id: str) -> GameRoom | None:
        return await self.get_room(game_id)

    async def _persist_move(self, room: GameRoom) -> None:
        async with self.session_factory() as session:
            game = await session.get(Game, room.id)
            game.moves = list(room.moves)
            if room.clock:
                now = time.monotonic()
                game.white_ms = max(0, room.clock.remaining_now(WHITE, now))
                game.black_ms = max(0, room.clock.remaining_now(BLACK, now))
            await session.commit()

    async def _on_finish(self, room: GameRoom) -> None:
        try:
            await self.finisher(room.id, room.result, room.reason, room.moves)
        finally:
            self.rooms.pop(room.id, None)
