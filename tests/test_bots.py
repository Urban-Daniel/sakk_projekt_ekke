from app.services.bots import LEVELS, get_level


def test_levels_sorted_and_unique():
    elos = [l.nominal_elo for l in LEVELS]
    assert elos == sorted(elos)
    assert len({l.key for l in LEVELS}) == len(LEVELS)


def test_uci_elo_lower_bound():
    for l in LEVELS:
        assert l.uci_elo is None or l.uci_elo >= 1320


def test_only_calibrated_levels_are_rated():
    for l in LEVELS:
        assert l.rated == (l.uci_elo is not None)
    assert not get_level("beginner").rated
    assert get_level("master").rated


def test_weaker_levels_think_less():
    assert LEVELS[0].depth < LEVELS[-1].depth
    assert get_level("nope") is None
