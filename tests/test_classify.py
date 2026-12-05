from app.services.classify import Eval, classify, cp_loss, select_worst


def test_thresholds():
    assert classify(10, 20) == "ok"
    assert classify(50, 20) == "inaccuracy"
    assert classify(100, 20) == "mistake"
    assert classify(300, 20) == "blunder"


def test_opening_moves_skipped_unless_serious():
    assert classify(70, 4) == "book"
    assert classify(150, 4) == "mistake"


def test_cp_loss_plain():
    assert cp_loss(Eval(cp=30), Eval(cp=-70)) == 100
    assert cp_loss(Eval(cp=30), Eval(cp=80)) == 0


def test_slower_mate_is_not_a_loss():
    assert cp_loss(Eval(mate=3), Eval(mate=5)) == 0
    assert cp_loss(Eval(mate=-2), Eval(mate=-1)) == 0


def test_losing_a_mate_or_allowing_one_is_serious():
    assert classify(cp_loss(Eval(mate=3), Eval(cp=200)), 30) == "blunder"
    assert classify(cp_loss(Eval(cp=150), Eval(mate=-2)), 30) == "blunder"


def test_flip_and_label():
    assert Eval(cp=35).flip() == Eval(cp=-35)
    assert Eval(mate=3).label() == "M3"
    assert Eval(mate=-3).label() == "-M3"
    assert Eval(cp=35).label() == "+0.35"


def test_select_worst_limits_filters_and_orders():
    recs = [{"ply": i, "color": "white", "loss": l, "class": c} for i, (l, c) in enumerate(
        [(400, "blunder"), (120, "mistake"), (60, "inaccuracy"), (310, "blunder"), (150, "mistake"), (90, "inaccuracy"), (10, "ok")], 1)]
    recs.append({"ply": 9, "color": "black", "loss": 500, "class": "blunder"})
    worst = select_worst(recs, "white", 5)
    assert len(worst) == 5
    assert all(r["color"] == "white" and r["class"] != "ok" for r in worst)
    assert [r["ply"] for r in worst] == sorted(r["ply"] for r in worst)
    assert 3 not in [r["ply"] for r in worst]  # a legenyhébb (60) kimarad
