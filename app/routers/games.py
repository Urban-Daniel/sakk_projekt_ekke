import secrets
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..db import get_session
from ..deps import get_current_user, get_hub, get_manager, get_pool
from ..models import Analysis, Game, User
from ..services import coach, social
from ..services.bots import LEVELS, get_level

router = APIRouter(prefix="/games", tags=["games"])


class CreateGame(BaseModel):
    mode: Literal["open", "link", "bot"]
    color: Literal["white", "black", "random"] = "random"
    base_seconds: int = Field(300, ge=0, le=7200)
    inc_seconds: int = Field(0, ge=0, le=60)
    rated: bool = False
    bot_level: str | None = None


class JoinByToken(BaseModel):
    token: str


class HintBody(BaseModel):
    level: Literal[1, 2, 3]


def _view(g: Game) -> dict:
    return {"id": g.id, "white_id": g.white_id, "black_id": g.black_id, "bot_level": g.bot_level, "rated": g.rated,
            "base_seconds": g.base_seconds, "inc_seconds": g.inc_seconds, "status": g.status,
            "invite_token": g.invite_token, "hints_used": g.hints_used}


async def _game_for(session: AsyncSession, game_id: str, user: User) -> Game:
    game = await session.get(Game, game_id)
    if not game or user.id not in (game.white_id, game.black_id):
        raise HTTPException(404, "Nincs ilyen játszma.")
    return game


@router.get("/bot-levels")
async def bot_levels():
    return [{"key": l.key, "name": l.name, "nominal_elo": l.nominal_elo, "rated": l.rated} for l in LEVELS]


@router.post("", status_code=201)
async def create_game(body: CreateGame, user: User = Depends(get_current_user),
                      session: AsyncSession = Depends(get_session), manager=Depends(get_manager)):
    color = body.color if body.color != "random" else ("white" if secrets.randbelow(2) else "black")
    game = Game(id=secrets.token_urlsafe(12), rated=body.rated, base_seconds=body.base_seconds,
                inc_seconds=body.inc_seconds, white_id=user.id if color == "white" else None,
                black_id=user.id if color == "black" else None)
    if body.base_seconds:
        game.white_ms = game.black_ms = body.base_seconds * 1000
    if body.mode == "bot":
        level = get_level(body.bot_level)
        if not level:
            raise HTTPException(400, "Ismeretlen botszint.")
        if body.rated and not level.rated:
            raise HTTPException(400, "Ez a botszint nem ad Elo-pontot (nincs kalibrált névleges Elo-ja).")
        game.bot_level, game.status = level.key, "active"
        game.base_seconds = game.inc_seconds = 0  # bot ellen nincs óra
        game.white_ms = game.black_ms = None
    elif body.mode == "link":
        game.invite_token = secrets.token_urlsafe(10)
    session.add(game)
    await session.commit()
    if game.status == "active":
        await manager.start(game.id)
    return _view(game)


@router.get("/open")
async def open_games(user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    games = (await session.scalars(select(Game).where(Game.status == "waiting", Game.invite_token.is_(None))
                                   .order_by(Game.created_at.desc()).limit(30))).all()
    out = []
    for g in games:
        creator_id = g.white_id or g.black_id
        if creator_id == user.id or await social.is_blocked(session, user.id, creator_id):
            continue
        creator = await session.get(User, creator_id)
        out.append({**_view(g), "creator": creator.username, "creator_elo": creator.elo,
                    "creator_color": "white" if g.white_id else "black"})
    return out


async def _join(session: AsyncSession, game: Game, user: User, manager, hub) -> dict:
    creator_id = game.white_id or game.black_id
    if game.status != "waiting" or creator_id == user.id:
        raise HTTPException(409, "Ehhez a játszmához nem csatlakozhatsz.")
    if await social.is_blocked(session, user.id, creator_id):
        raise HTTPException(403, "Nem csatlakozhatsz ehhez a játszmához.")
    if game.white_id is None:
        game.white_id = user.id
    else:
        game.black_id = user.id
    game.status = "active"
    await session.commit()
    await manager.start(game.id)
    await hub.push(creator_id, {"type": "game_started", "game_id": game.id})
    return _view(game)


@router.post("/join")
async def join_by_token(body: JoinByToken, user: User = Depends(get_current_user),
                        session: AsyncSession = Depends(get_session), manager=Depends(get_manager), hub=Depends(get_hub)):
    game = await session.scalar(select(Game).where(Game.invite_token == body.token))
    if not game:
        raise HTTPException(404, "Érvénytelen meghívó link.")
    return await _join(session, game, user, manager, hub)


@router.post("/{game_id}/join")
async def join_open(game_id: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session),
                    manager=Depends(get_manager), hub=Depends(get_hub)):
    game = await session.get(Game, game_id)
    if not game or game.invite_token:
        raise HTTPException(404, "Nincs ilyen nyitott játszma.")
    return await _join(session, game, user, manager, hub)


@router.get("/{game_id}")
async def get_game(game_id: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    game = await _game_for(session, game_id, user)
    return {**_view(game), "result": game.result, "reason": game.reason, "moves": game.moves}


@router.post("/{game_id}/hint")
async def hint(game_id: str, body: HintBody, user: User = Depends(get_current_user),
               session: AsyncSession = Depends(get_session), manager=Depends(get_manager), pool=Depends(get_pool)):
    game = await _game_for(session, game_id, user)
    # Csalás elleni védelem: emberi ellenfél elleni pontszámos meccsen nincs segítség.
    if game.bot_level is None and game.rated:
        raise HTTPException(403, "Pontszámos meccsen emberi ellenfél ellen nem kérhetsz segítséget.")
    if game.status != "active":
        raise HTTPException(409, "A játszma nem aktív.")
    room = await manager.get_room(game_id)
    if not room or room.color_of(user.id) != room.turn_color():
        raise HTTPException(409, "Csak a saját lépésed előtt kérhetsz tippet.")
    # Atomi limit: a számláló csak akkor nő, ha még a keretben vagyunk.
    res = await session.execute(update(Game).where(Game.id == game_id, Game.hints_used < settings.max_hints_per_game)
                                .values(hints_used=Game.hints_used + 1))
    if res.rowcount == 0:
        raise HTTPException(429, "Elfogytak a tippjeid ebben a játszmában.")
    unrated_now = False
    if game.rated:  # bot elleni pontszámos játszmában a segítség után a játszma barátságossá válik
        game.rated, unrated_now = False, True
    await session.commit()
    result = await coach.make_hint(pool, room.board.copy(), body.level)
    await session.refresh(game)
    return {**result, "hints_left": settings.max_hints_per_game - game.hints_used, "now_unrated": unrated_now}


@router.get("/{game_id}/analysis")
async def get_analysis(game_id: str, user: User = Depends(get_current_user),
                       session: AsyncSession = Depends(get_session)):
    await _game_for(session, game_id, user)
    analysis = await session.scalar(select(Analysis).where(Analysis.game_id == game_id))
    if not analysis:
        raise HTTPException(404, "Ehhez a játszmához nincs elemzés.")
    return {"status": analysis.status, "result": analysis.result}
