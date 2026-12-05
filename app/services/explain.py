"""Determinisztikus „miért volt jobb a másik lépés?” magyarázat a Stockfish adataiból.

Nem használ LLM-et, ezért API-kulcs nélkül is minden hibához ad értelmes szöveget.
Két réteg:
- facts_for: a python-chess állásokból kiszedi a tényeket (mattok, ütések, anyagmérleg);
- compose_why: a tényekből magyar szöveget épít (tiszta függvény, motor és sakktábla nélkül tesztelhető).
"""
import chess

from .classify import Eval
from .hu import PIECE_ACC, san_hu

VALUE = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}
MIN_MATERIAL_LOSS = 2  # ennél kisebb anyagi különbséget nem említünk (a motor poziciós okokból is jobbat találhat)


def _material(board: chess.Board, color: bool) -> int:
    return sum(v * (len(board.pieces(pt, color)) - len(board.pieces(pt, not color))) for pt, v in VALUE.items())


def _even_prefix(moves: list[chess.Move], limit: int) -> list[chess.Move]:
    """A változat első legfeljebb `limit` lépése, páros hosszra vágva: így a sor az ellenfél
    válaszával zárul, és az anyagmérleg nem a közepén megszakadt cserét méri."""
    n = min(limit, len(moves))
    return moves[: n - n % 2]


def _line_gain(board: chess.Board, moves: list[chess.Move], color: bool) -> int:
    b = board.copy()
    for mv in moves:
        b.push(mv)
    return _material(b, color) - _material(board, color)


def _captured_type(board: chess.Board, move: chess.Move) -> int | None:
    """A leütött bábu fajtája (a lépés előtti állásban), vagy None, ha nem ütés."""
    if board.is_en_passant(move):
        return chess.PAWN
    piece = board.piece_at(move.to_square)
    return piece.piece_type if piece else None


def facts_for(board_before: chess.Board, played: chess.Move, best_pv: list[chess.Move],
              after_pv: list[chess.Move], ev_before: Eval, ev_after: Eval) -> dict:
    """Tények egy hibás lépésről. `best_pv`: a motor főváltozata a lépés előtti állásból,
    `after_pv`: a főváltozat a lejátszott lépés utáni állásból (az ellenfél legjobb folytatása).
    Az értékelések a lépő fél szemszögéből valók."""
    color = board_before.turn
    best = best_pv[0] if best_pv else None
    after = board_before.copy()
    after.push(played)

    reply = after_pv[0] if after_pv and not after.is_game_over() else None
    reply_cap = _captured_type(after, reply) if reply else None
    best_cap = _captured_type(board_before, best) if best else None

    material_loss = None
    best_line = _even_prefix(best_pv, 4)
    tail = after_pv[:3]
    if len(tail) % 2 == 0:
        tail = tail[:-1]  # lejátszott + páratlan hosszú folytatás = páros hosszú sor
    if best_line and tail:
        material_loss = (_line_gain(board_before, best_line, color)
                         - _line_gain(board_before, [played, *tail], color))

    return {
        "played": san_hu(board_before.san(played)),
        "best": san_hu(board_before.san(best)) if best else None,
        "reply": san_hu(after.san(reply)) if reply else None,
        "reply_captures": PIECE_ACC[chess.piece_symbol(reply_cap)] if reply_cap else None,
        "best_captures": PIECE_ACC[chess.piece_symbol(best_cap)] if best_cap else None,
        "best_gives_check": bool(best and board_before.gives_check(best)),
        "after_mate": abs(ev_after.mate) if ev_after.mate is not None and ev_after.mate < 0 else None,
        "best_mate": ev_before.mate if ev_before.mate is not None and ev_before.mate > 0 else None,
        "material_loss": material_loss,
        "eval_before": ev_before.label(),
        "eval_after": ev_after.label(),
    }


def _moves_word(n: int) -> str:
    return f"{n} lépésben"


def compose_why(f: dict) -> str | None:
    """Magyar szöveg a tényekből: egy mondat arról, mi romlott el, egy arról, mit adott volna a legjobb lépés."""
    best = f.get("best")
    if not best:
        return None
    wrong, better = None, None

    if f.get("after_mate"):
        reply = f" ({f['reply']})" if f.get("reply") else ""
        wrong = f"A lépés után az ellenfél {_moves_word(f['after_mate'])} mattot adhat{reply}."
    elif f.get("reply_captures") and (f.get("material_loss") or 0) >= MIN_MATERIAL_LOSS:
        wrong = f"Az ellenfél a(z) {f['reply']} lépéssel leüti a {f['reply_captures']}, és anyagot nyer."
    elif (f.get("material_loss") or 0) >= MIN_MATERIAL_LOSS:
        wrong = (f"A motor főváltozata szerint ezzel kb. {f['material_loss']} gyalognyi anyagot veszítesz.")

    if f.get("best_mate"):
        better = f"A(z) {best} lépéssel {_moves_word(f['best_mate'])} mattot adhattál volna."
    elif f.get("best_captures") and (f.get("material_loss") or 0) > 0:
        better = f"A(z) {best} lépéssel leüthetted volna a {f['best_captures']}."
    elif f.get("best_gives_check") and (f.get("material_loss") or 0) > 0:
        better = f"A(z) {best} sakkot adott volna, így megtartottad volna a kezdeményezést."
    elif wrong:
        better = f"A(z) {best} megőrizte volna az állásodat."

    if not wrong and not better:
        return (f"A motor szerint a(z) {best} erősebb volt: az értékelés {f['eval_before']} → "
                f"{f['eval_after']} lett a lejátszott lépés után.")
    return " ".join(p for p in (wrong, better) if p)
