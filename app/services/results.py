"""Játszma lezárása: eredmény mentése, Elo és statisztika frissítése, elemzés ütemezése."""
import logging
from datetime import datetime, timezone

from sqlalchemy import select

from ..models import Analysis, Game, User
from . import elo
from .bots import get_level

log = logging.getLogger(__name__)
SCORE = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}


def make_finisher(session_factory, enqueue_analysis):
    async def finish_game(game_id: str, result: str, reason: str, moves: list[str]) -> None:
        async with session_factory() as session:
            game = await session.get(Game, game_id)
            if not game or game.status == "finished":
                return
            game.status, game.result, game.reason = "finished", result, reason
            game.moves, game.finished_at = list(moves), datetime.now(timezone.utc)
            score_white = SCORE[result]
            white = await session.get(User, game.white_id) if game.white_id else None
            black = await session.get(User, game.black_id) if game.black_id else None

            for user, score in ((white, score_white), (black, 1 - score_white)):
                if user:
                    if score == 1:
                        user.wins += 1
                    elif score == 0:
                        user.losses += 1
                    else:
                        user.draws += 1

            if game.rated:
                if white and black:
                    dw, db = elo.pair_deltas(white.elo, white.rated_games, black.elo, black.rated_games, score_white)
                    white.elo, black.elo = white.elo + dw, black.elo + db
                    game.elo_delta_white, game.elo_delta_black = dw, db
                else:
                    level = get_level(game.bot_level)
                    human, human_score = (white, score_white) if white else (black, 1 - score_white)
                    if human and level and level.rated:
                        d = elo.bot_delta(human.elo, human.rated_games, level.nominal_elo, human_score)
                        human.elo += d
                        if white:
                            game.elo_delta_white = d
                        else:
                            game.elo_delta_black = d
                for user in (white, black):
                    if user:
                        user.rated_games += 1

            analysis_needed = len(moves) >= 4
            if analysis_needed:
                session.add(Analysis(game_id=game.id, status="pending"))
            await session.commit()
        if analysis_needed:
            try:
                await enqueue_analysis(game_id)
            except Exception:
                log.exception("Az elemzés ütemezése nem sikerült (game=%s)", game_id)

    return finish_game
