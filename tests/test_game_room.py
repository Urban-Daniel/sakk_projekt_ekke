"""A játékszoba tesztjei (python-chess szükséges). Hamis WebSocketet használnak, adatbázis nélkül."""
import asyncio

from app.services.game_manager import GameRoom


class FakeWS:
    def __init__(self):
        self.sent: list[dict] = []

    async def send_json(self, payload):
        self.sent.append(payload)

    def errors(self):
        return [m for m in self.sent if m["type"] == "error"]


def make_room(**kw):
    finished = []

    async def on_finish(room):
        finished.append((room.result, room.reason))

    room = GameRoom("g1", 1, 2, None, on_finish=on_finish, **kw)
    return room, finished


async def connect_both(room):
    w1, w2 = FakeWS(), FakeWS()
    await room.connect(1, w1)
    await room.connect(2, w2)
    return w1, w2


async def test_illegal_move_rejected_and_state_unchanged():
    room, _ = make_room()
    w1, _ = await connect_both(room)
    await room.handle(1, {"type": "move", "uci": "e2e5"})
    assert w1.errors() and room.moves == []


async def test_wrong_turn_rejected():
    room, _ = make_room()
    _, w2 = await connect_both(room)
    await room.handle(2, {"type": "move", "uci": "e7e5"})
    assert w2.errors() and room.moves == []


async def test_fools_mate_ends_game():
    room, finished = make_room()
    await connect_both(room)
    for uid, uci in [(1, "f2f3"), (2, "e7e5"), (1, "g2g4"), (2, "d8h4")]:
        await room.handle(uid, {"type": "move", "uci": uci})
    assert finished == [("0-1", "checkmate")]


async def test_resign_and_draw_agreement():
    room, finished = make_room()
    await connect_both(room)
    await room.handle(1, {"type": "offer_draw"})
    await room.handle(1, {"type": "accept_draw"})  # a saját ajánlatot nem fogadhatja el
    assert finished == []
    await room.handle(2, {"type": "accept_draw"})
    assert finished == [("1/2-1/2", "agreement")]


async def test_resign():
    room, finished = make_room()
    await connect_both(room)
    await room.handle(2, {"type": "resign"})
    assert finished == [("1-0", "resign")]


async def test_threefold_repetition_is_claimed_automatically():
    room, finished = make_room()
    await connect_both(room)
    cycle = [(1, "g1f3"), (2, "g8f6"), (1, "f3g1"), (2, "f6g8")]
    for _ in range(2):
        for uid, uci in cycle:
            await room.handle(uid, {"type": "move", "uci": uci})
    assert finished and finished[0][0] == "1/2-1/2"


async def test_reconnect_within_grace_keeps_game_alive():
    room, finished = make_room(grace_s=0.2)
    w1, _ = await connect_both(room)
    await room.disconnect(1, w1)
    await asyncio.sleep(0.05)
    await room.connect(1, FakeWS())
    await asyncio.sleep(0.3)
    assert finished == [] and room.status == "active"


async def test_disconnect_timeout_loses():
    room, finished = make_room(grace_s=0.1)
    w1, _ = await connect_both(room)
    await room.disconnect(1, w1)
    await asyncio.sleep(0.3)
    assert finished == [("0-1", "disconnect_timeout")]


async def test_timeout_on_clock():
    room, finished = make_room(base_seconds=1)
    await connect_both(room)
    for uid, uci in [(1, "e2e4"), (2, "e7e5")]:
        await room.handle(uid, {"type": "move", "uci": uci})
    await asyncio.sleep(1.3)  # fehér órája lejár
    assert finished == [("0-1", "timeout")]


async def test_state_restored_after_reconnect():
    room, _ = make_room()
    w1, _ = await connect_both(room)
    await room.handle(1, {"type": "move", "uci": "e2e4"})
    fresh = FakeWS()
    await room.connect(1, fresh)
    assert fresh.sent[0]["moves"] == ["e2e4"] and fresh.sent[0]["turn"] == "black"
