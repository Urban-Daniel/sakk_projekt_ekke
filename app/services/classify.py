"""Lépésminősítés centipawn-veszteség alapján (tiszta függvények).

A kiértékelések mindig a LÉPŐ fél szemszögéből értendők. A mattértékeket külön kezeljük:
- mindkét kiértékelés matt a lépőnek vagy mindkettő matt ellene: nincs veszteség
  (pl. M3 helyett M5 még nyerő, a már vesztes állás nem romlik tovább);
- egyébként a matt ±1000 cp-nek számít (a kiértékeléseket ±1000-re vágjuk).
"""
from dataclasses import dataclass

CLAMP_CP = 1000
INACCURACY, MISTAKE, BLUNDER = 50, 100, 300
OPENING_PLIES = 8


@dataclass(frozen=True)
class Eval:
    cp: int | None = None
    mate: int | None = None   # + : a nézőpont szerinti fél mattot ad N lépésben, − : őt matttolják

    def flip(self) -> "Eval":
        return Eval(None if self.cp is None else -self.cp, None if self.mate is None else -self.mate)

    def value(self) -> int:
        if self.mate is not None:
            return CLAMP_CP if self.mate > 0 else -CLAMP_CP
        return max(-CLAMP_CP, min(CLAMP_CP, self.cp or 0))

    def label(self) -> str:
        if self.mate is not None:
            return f"M{self.mate}" if self.mate > 0 else f"-M{abs(self.mate)}"
        return f"{(self.cp or 0) / 100:+.2f}"


def cp_loss(before: Eval, after: Eval) -> int:
    if before.mate is not None and after.mate is not None and (before.mate > 0) == (after.mate > 0):
        return 0
    return max(0, before.value() - after.value())


def classify(loss: int, ply: int, opening_plies: int = OPENING_PLIES) -> str:
    """ok | inaccuracy | mistake | blunder | book. A nyitás első lépéseit nem minősítjük,
    kivéve, ha azok súlyos hibák."""
    if ply <= opening_plies and loss < MISTAKE:
        return "book"
    if loss >= BLUNDER:
        return "blunder"
    if loss >= MISTAKE:
        return "mistake"
    if loss >= INACCURACY:
        return "inaccuracy"
    return "ok"


def select_worst(records: list[dict], color: str, limit: int = 5) -> list[dict]:
    """Az adott fél legsúlyosabb hibái (legfeljebb `limit`), lépéssorrendben."""
    bad = [r for r in records if r["color"] == color and r["class"] in ("inaccuracy", "mistake", "blunder")]
    bad.sort(key=lambda r: r["loss"], reverse=True)
    return sorted(bad[:limit], key=lambda r: r["ply"])
