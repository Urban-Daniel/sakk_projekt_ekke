"""Edző: háromfokozatú tipp. A Stockfish számol, az LLM csak megfogalmaz, a szerver ellenőriz."""
import json
import logging

import chess

from ..config import settings
from . import llm
from .classify import Eval
from .guards import leaks_move
from .hu import NAMING_RULE, PIECE_HU as _PIECE_BY_SYMBOL, localize_text, san_hu

log = logging.getLogger(__name__)
PIECE_HU = {pt: _PIECE_BY_SYMBOL[chess.piece_symbol(pt)] for pt in
            (chess.PAWN, chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN, chess.KING)}
MAX_ATTEMPTS = 3

SYSTEM = {
    1: ("Te egy barátságos sakkedző vagy. Kapsz egy Stockfish-elemzést. Adj EGY mondatos, általános tippet "
        "(pl. királybiztonság, anyagi fenyegetés, centrum, fejlődés, vonal). TILOS lépést, mezőt vagy "
        "konkrét figurát megnevezni. Magyarul, tegezve. " + NAMING_RULE),
    2: ("Te egy barátságos sakkedző vagy. Kapsz egy Stockfish-elemzést. Mondd meg egy-két mondatban, melyik "
        "figura vagy melyik terület (pl. a királynő, a királyszárny) a lényeges. TILOS a lépést vagy a célmezőt "
        "megnevezni. Magyarul, tegezve. " + NAMING_RULE),
    3: ("Te egy barátságos sakkedző vagy. Kapsz egy Stockfish-elemzést. Magyarázd el 1-2 mondatban, miért a "
        "megadott legjobb lépés a legjobb. Csak az adatokban szereplő lépésekre hivatkozz. Magyarul, tegezve. " + NAMING_RULE),
}


def eval_from_score(pov_score) -> Eval:
    mate = pov_score.mate()
    return Eval(mate=mate) if mate is not None else Eval(cp=pov_score.score())


async def analyse_position(pool, board: chess.Board) -> dict:
    """Strukturált Stockfish-adat a tipphez (a lépő fél szemszögéből)."""
    info = await pool.analyse(board, settings.hint_depth)
    pv = info.get("pv", [])
    tmp, pv_san = board.copy(), []
    for mv in pv[:5]:
        pv_san.append(tmp.san(mv))
        tmp.push(mv)
    best = pv[0]
    data = {"best_move_san": pv_san[0], "best_move_uci": best.uci(), "eval": eval_from_score(info["score"].pov(board.turn)).label(),
            "main_line": pv_san, "moving_piece": PIECE_HU[board.piece_type_at(best.from_square)],
            "is_capture": board.is_capture(best), "gives_check": board.gives_check(best), "threat": None}
    if not board.is_check():  # fenyegetés: mit lépne az ellenfél, ha most passzolnánk
        nb = board.copy()
        nb.push(chess.Move.null())
        t_info = await pool.analyse(nb, 10)
        if t_info.get("pv"):
            t_mv = t_info["pv"][0]
            data["threat"] = {"move_san": nb.san(t_mv), "is_capture": nb.is_capture(t_mv),
                              "gives_check": nb.gives_check(t_mv),
                              "eval_for_opponent": eval_from_score(t_info["score"].pov(nb.turn)).label()}
    return data


def fallback_hint(level: int, data: dict) -> str:
    """Adatból sablonnal képzett tipp: soha nem árulhatja el a lépést."""
    if level == 1:
        if data.get("threat") and data["threat"]["is_capture"]:
            return "Nézd meg, mit fenyeget az ellenfél, mielőtt lépsz: valamelyik figurád veszélyben lehet."
        if data.get("gives_check"):
            return "Van egy erős, kényszerítő ötlet az állásban. Keresd meg a sakkadási lehetőségeket!"
        return "Mielőtt lépsz, rendezd a figuráidat, és gondold végig az ellenfél legerősebb válaszát."
    if level == 2:
        return f"Érdemes alaposan megvizsgálni a {data['moving_piece']} lehetőségeit ebben az állásban."
    return f"A motor szerint a legjobb lépés: {san_hu(data['best_move_san'])}."


async def make_hint(pool, board: chess.Board, level: int) -> dict:
    data = await analyse_position(pool, board)
    if level == 3:
        try:
            text = await llm.complete(SYSTEM[3], json.dumps(data, ensure_ascii=False), max_tokens=250)
        except llm.LLMUnavailable:
            text = fallback_hint(3, data)
        return {"level": 3, "move": data["best_move_san"], "move_hu": san_hu(data["best_move_san"]),
                "text": localize_text(text)}
    for _ in range(MAX_ATTEMPTS):
        try:
            text = await llm.complete(SYSTEM[level], json.dumps(data, ensure_ascii=False), max_tokens=200)
        except llm.LLMUnavailable:
            break
        if text and not leaks_move(text, data["best_move_san"], data["best_move_uci"], level):
            return {"level": level, "text": localize_text(text)}
        log.info("A tipp elutasítva (elárulta a lépést), újragenerálás")
    return {"level": level, "text": fallback_hint(level, data)}
