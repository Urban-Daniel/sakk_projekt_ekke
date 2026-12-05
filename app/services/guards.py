"""Az LLM kimenetének ellenőrzése (tiszta függvények).

- leaks_move: az 1–2. szintű tipp nem árulhatja el a legjobb lépést.
- invented_moves: az elemzés magyarázata csak a Stockfish adataiban szereplő lépéseket említheti.
"""
import re

SAN_RE = re.compile(
    r"(?<!\w)(O-O-O|O-O|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|[a-h]x[a-h][1-8](?:=[QRBN])?|[a-h][1-8](?:=[QRBN])?)[+#]?(?!\w)"
)
_SQUARE = re.compile(r"[a-h][1-8]")


def _norm(token: str) -> str:
    return token.rstrip("+#")


def _squares_in(token: str) -> set[str]:
    """A SAN-tokenben szereplő mezők (a célmező biztosan benne van)."""
    if token.startswith("O"):
        return set()
    return set(_SQUARE.findall(token.split("=")[0]))


def mentioned_squares(text: str) -> set[str]:
    squares: set[str] = set()
    for m in SAN_RE.finditer(text):
        squares |= _squares_in(m.group(0))
    return squares


def leaks_move(text: str, best_san: str, best_uci: str, level: int) -> bool:
    """True, ha a szöveg elárulja a legjobb lépést.
    1. szint: sem a kiinduló, sem a célmező nem szerepelhet.
    2. szint: a kiinduló mező (a figura) szerepelhet, a célmező és a lépés nem."""
    lowered = text.lower()
    san = _norm(best_san)
    tokens = {_norm(m.group(0)) for m in SAN_RE.finditer(text)}
    if san in tokens or best_uci.lower() in lowered.replace(" ", ""):
        return True
    if san.startswith("O") and ("sánc" in lowered or "o-o" in lowered or "0-0" in lowered):
        return True
    squares = mentioned_squares(text)
    frm, dest = best_uci[:2], best_uci[2:4]
    if dest in squares:
        return True
    return level <= 1 and frm in squares


def invented_moves(text: str, allowed_sans: set[str]) -> list[str]:
    """Azok a lépések/mezők a szövegben, amelyek nem szerepelnek az engedélyezett adatokban."""
    allowed = {_norm(s) for s in allowed_sans}
    allowed_squares: set[str] = set()
    for s in allowed:
        allowed_squares |= _squares_in(s)
    bad = []
    for m in SAN_RE.finditer(text):
        tok = _norm(m.group(0))
        if tok in allowed:
            continue
        if _SQUARE.fullmatch(tok) and tok in allowed_squares:
            continue
        bad.append(tok)
    return bad
