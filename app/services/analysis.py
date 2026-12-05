"""Játékvégi elemzés: Stockfish minden lépést fix mélységgel értékel, az LLM csak a
legsúlyosabb hibákat magyarázza el a strukturált adatból."""
import json
import logging
import os

import chess

from ..config import settings
from . import llm
from .classify import OPENING_PLIES, Eval, classify, cp_loss, select_worst
from .coach import eval_from_score
from .explain import compose_why, facts_for
from .guards import invented_moves
from .hu import NAMING_RULE, localize_text, san_hu, san_line_hu

log = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "Te egy barátságos sakkedző vagy. Kapsz egy Stockfish által készített strukturált elemzést. "
    "Csak az abban szereplő adatokra támaszkodj, saját lépést vagy értékelést ne találj ki. "
    "Minden hibához írd le: mi történt egyszerűen, mi volt a jobb lépés és miért, és adj egy konkrét "
    "gyakorlási tippet. Magyarul, tegező, bátorító hangnemben, hibánként legfeljebb 4 mondat. \n"
    + NAMING_RULE + "\n\n"
    'Válaszolj KIZÁRÓLAG JSON tömbként, markdown nélkül: [{"ply": <szám>, "text": "<magyarázat>"}], '
    "a bemenetben kapott minden hibához egy elemmel."
)
GENERIC_TIP = "Gyakorlási tipp: lépés előtt mindig nézd meg, mit fenyeget az ellenfél."


def book_plies(moves_uci: list[str], book_path: str) -> set[int] | None:
    """A Polyglot-nyitókönyvben szereplő nyitólépések (1-alapú félléptek). None, ha nincs könyv:
    ilyenkor a classify heurisztikája (az első 8 fél-lépés) érvényes."""
    if not book_path or not os.path.exists(book_path):
        return None
    import chess.polyglot

    board, plies = chess.Board(), set()
    with chess.polyglot.open_reader(book_path) as reader:
        for i, uci in enumerate(moves_uci):
            move = chess.Move.from_uci(uci)
            if not any(entry.move == move for entry in reader.find_all(board)):
                break  # a könyvből kilépés után minden lépést minősítünk
            plies.add(i + 1)
            board.push(move)
    return plies


async def analyze_moves(pool, moves_uci: list[str], depth: int | None = None, book_path: str | None = None) -> list[dict]:
    depth = depth or settings.analysis_depth
    book = book_plies(moves_uci, settings.book_path if book_path is None else book_path)
    board = chess.Board()
    positions = []  # minden állás: kiértékelés fehér szemszögéből, legjobb lépés, fő variáns (SAN és lépésobjektumok)
    boards = []     # a lépések előtti állások (a hibamagyarázathoz)
    played_sans = []
    for i in range(len(moves_uci) + 1):
        boards.append(board.copy())
        if board.is_game_over():
            ev = Eval(cp=0) if not board.is_checkmate() else None
            positions.append({"eval_white": ev, "best_san": None, "pv_san": [], "pv": [], "terminal": True})
        else:
            info = await pool.analyse(board, depth)
            pv = list(info.get("pv", []))
            tmp, pv_san = board.copy(), []
            for mv in pv[:5]:
                pv_san.append(tmp.san(mv))
                tmp.push(mv)
            positions.append({"eval_white": eval_from_score(info["score"].white()), "best_san": pv_san[0] if pv_san else None,
                              "pv_san": pv_san, "pv": pv, "terminal": False})
        if i < len(moves_uci):
            move = chess.Move.from_uci(moves_uci[i])
            played_sans.append(board.san(move))
            board.push(move)

    records = []
    for i, uci in enumerate(moves_uci):
        color = "white" if i % 2 == 0 else "black"
        before, after = positions[i], positions[i + 1]
        ev_before = before["eval_white"] if color == "white" else before["eval_white"].flip()
        if after["eval_white"] is None:  # a lépés mattot adott: nem lehet hiba
            ev_after, loss = ev_before, 0
        else:
            ev_after = after["eval_white"] if color == "white" else after["eval_white"].flip()
            loss = cp_loss(ev_before, ev_after)
        ply = i + 1
        cls = "book" if book and ply in book else classify(loss, ply, 0 if book is not None else OPENING_PLIES)
        best_move = before["pv"][0] if before["pv"] else None
        why = None
        if cls in ("inaccuracy", "mistake", "blunder") and best_move is not None and best_move.uci() != uci:
            why = compose_why(facts_for(boards[i], chess.Move.from_uci(uci), before["pv"], after["pv"], ev_before, ev_after))
        records.append({"ply": ply, "move_number": (i // 2) + 1, "color": color, "played": played_sans[i],
                        "uci": uci, "played_hu": san_hu(played_sans[i]),
                        "eval_before": ev_before.label(), "eval_after": ev_after.label(), "loss": loss,
                        "class": cls, "best": before["best_san"], "best_hu": san_hu(before["best_san"]),
                        "best_uci": best_move.uci() if best_move else None,
                        "main_line": before["pv_san"], "main_line_hu": san_line_hu(before["pv_san"]), "why": why})
    return records


def side_summary(records: list[dict], color: str) -> dict:
    mine = [r for r in records if r["color"] == color]
    counts = {k: sum(1 for r in mine if r["class"] == k) for k in ("ok", "inaccuracy", "mistake", "blunder", "book")}
    graded = [r["loss"] for r in mine if r["class"] != "book"]
    return {"counts": counts, "avg_cp_loss": round(sum(graded) / len(graded)) if graded else 0}


def _fallback_text(r: dict) -> str:
    return (f"A(z) {r['move_number']}. lépésben a(z) {r['played_hu']} gyengébb volt "
            f"({r['eval_before']} → {r['eval_after']}). {GENERIC_TIP}")


async def explain_side(records: list[dict], color: str) -> list[dict]:
    worst = select_worst(records, color, 5)
    if not worst:
        return []
    payload = [{"ply": r["ply"], "move_number": r["move_number"], "played_move": r["played"],
                "eval_before": r["eval_before"], "eval_after": r["eval_after"],
                "best_alternative": r["best"], "main_line": r["main_line"]} for r in worst]
    allowed = {s for r in worst for s in [r["played"], r["best"], *r["main_line"]] if s}
    texts: dict[int, str] = {}
    for _ in range(2):  # egy újrapróbálkozás, ha az LLM kitalált lépést említ
        try:
            raw = await llm.complete(SYSTEM_PROMPT, json.dumps(payload, ensure_ascii=False), max_tokens=1200)
            items = json.loads(raw.strip().removeprefix("```json").removesuffix("```").strip())
            texts = {int(i["ply"]): str(i["text"]) for i in items}
        except (llm.LLMUnavailable, ValueError, KeyError, TypeError):
            break
        if all(not invented_moves(t, allowed) for t in texts.values()):
            break
        log.info("Az LLM-magyarázat kitalált lépést tartalmazott, újrapróbálás")
        texts = {p: t for p, t in texts.items() if not invented_moves(t, allowed)}
    out = []
    for r in worst:
        text = texts.get(r["ply"])
        if not text or invented_moves(text, allowed):
            text = _fallback_text(r)
        # Ellenőrzés után: a szövegben maradt SAN-lépések magyar jelölésre cserélődnek (Qxf5 → Királynő xf5).
        out.append({**r, "explanation": localize_text(text)})
    return out


async def run_analysis(pool, moves_uci: list[str]) -> dict:
    records = await analyze_moves(pool, moves_uci)
    return {"moves": records,
            "white": {**side_summary(records, "white"), "mistakes": await explain_side(records, "white")},
            "black": {**side_summary(records, "black"), "mistakes": await explain_side(records, "black")}}
