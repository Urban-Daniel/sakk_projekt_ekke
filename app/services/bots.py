"""Botszintek táblája. A pontszámos játszmához csak kalibrált (UCI_Elo-s) szint használható.

A Stockfish UCI_Elo alsó határa nagyjából 1320, ezért a gyengébb szinteknél
a Skill Level és a keresési mélység kombinációja szabályozza az erősséget.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class BotLevel:
    key: str
    name: str
    skill_level: int          # Stockfish "Skill Level" (0–20)
    uci_elo: int | None       # None = nincs UCI_Elo-korlátozás
    depth: int                # keresési mélység
    movetime_ms: int          # időkorlát lépésenként
    nominal_elo: int          # a rögzített névleges Elo

    @property
    def rated(self) -> bool:
        """Csak a kalibrált szint adhat Elo-pontot."""
        return self.uci_elo is not None


LEVELS: list[BotLevel] = [
    BotLevel("beginner", "Kezdő", 0, None, 1, 100, 600),
    BotLevel("novice", "Újonc", 3, None, 2, 150, 900),
    BotLevel("amateur", "Amatőr", 6, None, 4, 200, 1150),
    BotLevel("intermediate", "Haladó", 10, 1400, 8, 400, 1400),
    BotLevel("club", "Klubjátékos", 14, 1700, 10, 600, 1700),
    BotLevel("candidate", "Mester-jelölt", 17, 2000, 12, 800, 2000),
    BotLevel("master", "Mester", 19, 2400, 14, 1000, 2400),
    BotLevel("grandmaster", "Nagymester", 20, 3000, 18, 1500, 3000),
]
BY_KEY = {lvl.key: lvl for lvl in LEVELS}


def get_level(key: str | None) -> BotLevel | None:
    return BY_KEY.get(key) if key else None
