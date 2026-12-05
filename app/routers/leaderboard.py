from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..db import get_session
from ..models import User

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


@router.get("")
async def leaderboard(page: int = Query(1, ge=1), per_page: int = Query(20, ge=1, le=100),
                      session: AsyncSession = Depends(get_session)):
    """Csak a legalább N lejátszott pontszámos játszmával rendelkezők szerepelnek."""
    cond = User.rated_games >= settings.leaderboard_min_games
    total = await session.scalar(select(func.count()).select_from(User).where(cond))
    rows = (await session.scalars(select(User).where(cond).order_by(User.elo.desc(), User.id)
                                  .limit(per_page).offset((page - 1) * per_page))).all()
    return {"total": total, "page": page, "per_page": per_page, "min_games": settings.leaderboard_min_games,
            "items": [{"rank": (page - 1) * per_page + i + 1, "username": u.username, "elo": u.elo,
                       "rated_games": u.rated_games} for i, u in enumerate(rows)]}
