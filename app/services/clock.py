"""Szerveroldali sakkóra (alapidő + növekmény). Az időt kívülről kapja, így tesztelhető."""
from dataclasses import dataclass, field

WHITE, BLACK = "white", "black"


def other(color: str) -> str:
    return BLACK if color == WHITE else WHITE


@dataclass
class Clock:
    base_ms: int
    inc_ms: int
    remaining: dict[str, int] = field(default_factory=dict)
    turn: str = WHITE
    running: bool = False
    last_tick: float = 0.0

    def __post_init__(self):
        if not self.remaining:
            self.remaining = {WHITE: self.base_ms, BLACK: self.base_ms}

    def start(self, turn: str, now: float) -> None:
        self.turn, self.running, self.last_tick = turn, True, now

    def remaining_now(self, color: str, now: float) -> int:
        left = self.remaining[color]
        if self.running and color == self.turn:
            left -= int((now - self.last_tick) * 1000)
        return left

    def press(self, mover: str, now: float) -> None:
        """A lépő fél órájának leállítása: levonja az eltelt időt, hozzáadja a növekményt."""
        if not self.running:
            return
        self.remaining[mover] = self.remaining_now(mover, now) + self.inc_ms
        self.turn, self.last_tick = other(mover), now

    def flagged(self, now: float) -> str | None:
        if self.running and self.remaining_now(self.turn, now) <= 0:
            return self.turn
        return None
