from app.services.hu import localize_text, san_hu, san_line_hu


def test_piece_moves_use_hungarian_names():
    assert san_hu("Qxf5+") == "Királynő xf5+"
    assert san_hu("Nf3") == "Huszár f3"
    assert san_hu("Bc4") == "Futó c4"
    assert san_hu("Re1") == "Bástya e1"
    assert san_hu("Kg1") == "Király g1"
    assert san_hu("Nbd2") == "Huszár bd2"


def test_pawn_castling_and_promotion():
    assert san_hu("e4") == "e4"
    assert san_hu("exd5") == "exd5"
    assert san_hu("O-O") == "Rövid sánc"
    assert san_hu("O-O-O+") == "Hosszú sánc+"
    assert san_hu("e8=Q#") == "e8=Királynő#"
    assert san_hu(None) is None


def test_localize_text_replaces_only_moves():
    out = localize_text("A Qxf5 helyett a Nf3 volt jobb, de az e4 mező is jó.")
    assert out == "A Királynő xf5 helyett a Huszár f3 volt jobb, de az e4 mező is jó."


def test_localize_text_is_idempotent():
    once = localize_text("Qxf5+ és O-O után e8=Q")
    assert localize_text(once) == once


def test_line():
    assert san_line_hu(["e4", "Nc6", "O-O"]) == ["e4", "Huszár c6", "Rövid sánc"]
