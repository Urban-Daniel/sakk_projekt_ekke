from app.services.guards import invented_moves, leaks_move


def test_level1_blocks_san_uci_and_squares():
    assert leaks_move("Játszd az Nf3 lépést!", "Nf3", "g1f3", 1)
    assert leaks_move("Próbáld a g1f3 lépést", "Nf3", "g1f3", 1)
    assert leaks_move("Nézd meg az f3 mezőt", "Nf3", "g1f3", 1)
    assert leaks_move("A g1 mezőn álló figura fontos", "Nf3", "g1f3", 1)


def test_level1_allows_general_theme():
    assert not leaks_move("A királyod biztonsága veszélyben van, fejleszd a figuráidat.", "Nf3", "g1f3", 1)


def test_level2_allows_source_square_not_destination():
    assert not leaks_move("A g1 mezőn álló huszár a lényeges.", "Nf3", "g1f3", 2)
    assert leaks_move("A huszárt vidd az f3 mezőre.", "Nf3", "g1f3", 2)


def test_castling_leak():
    assert leaks_move("Sáncolj rövidre!", "O-O", "e1g1", 2)
    assert leaks_move("Játszd az O-O lépést", "O-O", "e1g1", 1)


def test_pawn_capture_and_check_suffix():
    assert leaks_move("Az exd5+ lépés erős.", "exd5+", "e4d5", 2)
    assert not leaks_move("A centrum feletti harc dönt.", "exd5+", "e4d5", 2)


def test_invented_moves_detected():
    allowed = {"Qxf7+", "Nf3", "Bc4"}
    assert invented_moves("A Qxf7+ lépés mattot ad, nem a Bc4.", allowed) == []
    assert invented_moves("Jobb lett volna a Rd1.", allowed) == ["Rd1"]
    assert invented_moves("A királynő az f7 mezőn erős.", allowed) == []
    assert invented_moves("Az a5 lépés is jó volt.", allowed) == ["a5"]
