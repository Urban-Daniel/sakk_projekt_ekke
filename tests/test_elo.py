from app.services import elo


def test_expected_equal():
    assert abs(elo.expected_score(1500, 1500) - 0.5) < 1e-9


def test_k_factor():
    assert elo.k_factor(0, 1200) == 40
    assert elo.k_factor(29, 1200) == 40
    assert elo.k_factor(30, 1200) == 20
    assert elo.k_factor(100, 2400) == 10
    assert elo.k_factor(100, 2399) == 20


def test_pair_zero_sum_all_results():
    for score in (1.0, 0.5, 0.0):
        for ra, ga, rb, gb in [(1200, 0, 1200, 0), (1800, 100, 1300, 5), (2450, 300, 2100, 80)]:
            da, db = elo.pair_deltas(ra, ga, rb, gb, score)
            assert da + db == 0


def test_win_loss_draw_equal_experienced():
    assert elo.pair_deltas(1500, 50, 1500, 50, 1.0) == (10, -10)
    assert elo.pair_deltas(1500, 50, 1500, 50, 0.0) == (-10, 10)
    assert elo.pair_deltas(1500, 50, 1500, 50, 0.5) == (0, 0)


def test_beginner_vs_experienced_uses_mean_k():
    # K = (40 + 20) / 2 = 30 -> egyenlő pontnál győzelem +15
    assert elo.pair_deltas(1200, 0, 1200, 50, 1.0) == (15, -15)


def test_upset_gives_more_than_favourite_win():
    upset, _ = elo.pair_deltas(1200, 50, 1600, 50, 1.0)
    favourite, _ = elo.pair_deltas(1600, 50, 1200, 50, 1.0)
    assert upset > favourite > 0


def test_draw_favours_weaker():
    weaker, stronger = elo.pair_deltas(1200, 50, 1600, 50, 0.5)
    assert weaker > 0 > stronger


def test_bot_gain_capped():
    # 1200-as kezdő (K=40) 2400-as bot ellen: nyers nyereség ~40, korlát 12
    assert elo.bot_delta(1200, 0, 2400, 1.0) == elo.BOT_MAX_GAIN


def test_no_points_for_beating_much_weaker_bot():
    assert elo.bot_delta(1800, 50, 1400, 1.0) == 0
    assert elo.bot_delta(1500, 50, 1400, 1.0) > 0


def test_bot_loss_still_costs_points():
    assert elo.bot_delta(1800, 50, 1400, 0.0) < 0
