from app.services.clock import Clock, WHITE, BLACK


def test_clock_does_not_run_before_start():
    c = Clock(60_000, 1_000)
    assert c.remaining_now(WHITE, 100.0) == 60_000
    c.press(WHITE, 100.0)
    assert c.remaining[WHITE] == 60_000


def test_press_deducts_and_adds_increment():
    c = Clock(60_000, 2_000)
    c.start(WHITE, 0.0)
    c.press(WHITE, 5.0)
    assert c.remaining[WHITE] == 60_000 - 5_000 + 2_000
    assert c.turn == BLACK
    assert c.remaining_now(BLACK, 8.0) == 60_000 - 3_000


def test_flagged():
    c = Clock(10_000, 0)
    c.start(WHITE, 0.0)
    assert c.flagged(9.9) is None
    assert c.flagged(10.0) == WHITE
