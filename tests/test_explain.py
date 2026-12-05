import chess

from app.services.classify import Eval
from app.services.explain import compose_why, facts_for


def test_compose_mate_against():
    text = compose_why({"best": "Futó c4", "after_mate": 1, "reply": "Királynő xf7#", "best_mate": None,
                        "material_loss": None, "eval_before": "+0.30", "eval_after": "-M1"})
    assert "1 lépésben mattot adhat" in text and "Királynő xf7#" in text


def test_compose_material_loss_and_better_capture():
    text = compose_why({"best": "Huszár xe5", "reply": "Futó xb5", "reply_captures": "huszárt", "best_captures": "gyalogot",
                        "material_loss": 4, "eval_before": "+1.0", "eval_after": "-1.5"})
    assert "leüti a huszárt" in text and "leüthetted volna a gyalogot" in text


def test_compose_fallback_uses_evals():
    text = compose_why({"best": "Huszár f3", "eval_before": "+0.50", "eval_after": "-0.30"})
    assert "Huszár f3" in text and "+0.50" in text


def test_compose_without_best_move_is_none():
    assert compose_why({"best": None}) is None


def test_facts_scholars_mate():
    """1.e4 e5 2.Qh5 Nc6 3.Bc4 Nf6?? 4.Qxf7# — a Nf6 mattot enged."""
    board = chess.Board()
    for san in ["e4", "e5", "Qh5", "Nc6", "Bc4"]:
        board.push_san(san)
    played = chess.Move.from_uci("g8f6")
    reply = chess.Move.from_uci("h5f7")
    best = chess.Move.from_uci("g7g6")
    facts = facts_for(board, played, [best], [reply], Eval(cp=-150), Eval(mate=-1))
    assert facts["after_mate"] == 1
    assert facts["played"] == "Huszár f6"
    assert facts["reply"] == "Királynő xf7#"
    assert facts["reply_captures"] == "gyalogot"
    assert "mattot adhat" in compose_why(facts)
