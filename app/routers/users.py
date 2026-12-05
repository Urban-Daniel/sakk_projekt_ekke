from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_session
from ..deps import get_current_user
from ..models import Analysis, Game, User
from ..services.bots import get_level

router = APIRouter(prefix="/users", tags=["users"])


def profile(user: User) -> dict:
    return {"id": user.id, "username": user.username, "elo": user.elo, "rated_games": user.rated_games,
            "wins": user.wins, "losses": user.losses, "draws": user.draws}


@router.get("/me")
async def my_profile(user: User = Depends(get_current_user)):
    return profile(user)


@router.get("/me/games")
async def my_games(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
                   user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    q = (select(Game).where(Game.status == "finished", or_(Game.white_id == user.id, Game.black_id == user.id))
         .order_by(Game.finished_at.desc()).limit(limit).offset(offset))
    games = (await session.scalars(q)).all()
    analyses = {a.game_id: a.status for a in (await session.scalars(
        select(Analysis).where(Analysis.game_id.in_([g.id for g in games])))).all()} if games else {}
    items = []
    for g in games:
        mine = "white" if g.white_id == user.id else "black"
        opp_id = g.black_id if mine == "white" else g.white_id
        if opp_id:
            opponent = await session.scalar(select(User.username).where(User.id == opp_id))
        else:
            level = get_level(g.bot_level)
            opponent = f"Bot ({level.name})" if level else "Bot"
        score = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}[g.result]
        mine_score = score if mine == "white" else 1 - score
        items.append({"id": g.id, "color": mine, "opponent": opponent, "rated": g.rated, "result": g.result,
                      "outcome": "win" if mine_score == 1 else "loss" if mine_score == 0 else "draw",
                      "reason": g.reason, "elo_delta": g.elo_delta_white if mine == "white" else g.elo_delta_black,
                      "finished_at": g.finished_at, "analysis": analyses.get(g.id)})
    return items


@router.get("/{username}")
async def public_profile(username: str, session: AsyncSession = Depends(get_session),
                         _: User = Depends(get_current_user)):
    user = await session.scalar(select(User).where(User.username == username))
    if not user:
        raise HTTPException(404, "Nincs ilyen felhasználó.")
    return profile(user)
