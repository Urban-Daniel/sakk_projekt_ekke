from unittest.mock import AsyncMock

from sqlalchemy import select

from app.models import Analysis, Game, User
from tests.conftest import register


def patch_hint(monkeypatch):
    fake = AsyncMock(return_value={"level": 1, "text": "Nézd át a király biztonságát."})
    monkeypatch.setattr("app.routers.games.coach.make_hint", fake)
    return fake


async def make_bot_game(env, user, rated=False, level="master"):
    r = await env.client.post("/api/games", json={"mode": "bot", "bot_level": level, "rated": rated, "color": "white"}, headers=user["headers"])
    assert r.status_code == 201, r.text
    return r.json()


async def test_bot_levels_listed(env):
    u = await register(env, "g1")
    levels = (await env.client.get("/api/games/bot-levels", headers=u["headers"])).json()
    assert levels[0]["key"] == "beginner" and not levels[0]["rated"] and levels[-1]["rated"]


async def test_rated_bot_game_requires_calibrated_level(env):
    u = await register(env, "g2")
    bad = await env.client.post("/api/games", json={"mode": "bot", "bot_level": "beginner", "rated": True}, headers=u["headers"])
    assert bad.status_code == 400
    assert (await env.client.post("/api/games", json={"mode": "bot", "bot_level": "nincs"}, headers=u["headers"])).status_code == 400
    ok = await make_bot_game(env, u, rated=True)
    assert ok["status"] == "active" and ok["base_seconds"] == 0  # bot ellen nincs óra


async def test_open_challenge_flow(env):
    a, b = await register(env, "oa"), await register(env, "ob")
    g = (await env.client.post("/api/games", json={"mode": "open", "base_seconds": 300, "inc_seconds": 3, "color": "white"}, headers=a["headers"])).json()
    assert g["status"] == "waiting"
    assert g["id"] not in [x["id"] for x in (await env.client.get("/api/games/open", headers=a["headers"])).json()]  # saját nem látszik
    assert g["id"] in [x["id"] for x in (await env.client.get("/api/games/open", headers=b["headers"])).json()]
    assert (await env.client.post(f"/api/games/{g['id']}/join", headers=a["headers"])).status_code == 409  # magához nem
    joined = await env.client.post(f"/api/games/{g['id']}/join", headers=b["headers"])
    assert joined.status_code == 200 and joined.json()["status"] == "active"
    assert (await env.client.post(f"/api/games/{g['id']}/join", headers=b["headers"])).status_code == 409


async def test_link_challenge_flow(env):
    a, b = await register(env, "la"), await register(env, "lb")
    g = (await env.client.post("/api/games", json={"mode": "link", "base_seconds": 600}, headers=a["headers"])).json()
    assert g["invite_token"]
    assert g["id"] not in [x["id"] for x in (await env.client.get("/api/games/open", headers=b["headers"])).json()]  # a linkes játszma nem nyilvános
    r = await env.client.post("/api/games/join", json={"token": g["invite_token"]}, headers=b["headers"])
    assert r.status_code == 200 and r.json()["status"] == "active"
    assert (await env.client.post("/api/games/join", json={"token": "ismeretlen"}, headers=b["headers"])).status_code == 404


async def test_cannot_read_foreign_game(env):
    a, b = await register(env, "fa"), await register(env, "fb")
    g = await make_bot_game(env, a)
    assert (await env.client.get(f"/api/games/{g['id']}", headers=b["headers"])).status_code == 404


async def test_no_hint_in_rated_human_game(env, monkeypatch):
    patch_hint(monkeypatch)
    a, b = await register(env, "ha"), await register(env, "hb")
    g = (await env.client.post("/api/games", json={"mode": "open", "rated": True, "base_seconds": 300, "color": "white"}, headers=a["headers"])).json()
    await env.client.post(f"/api/games/{g['id']}/join", headers=b["headers"])
    r = await env.client.post(f"/api/games/{g['id']}/hint", json={"level": 1}, headers=a["headers"])
    assert r.status_code == 403


async def test_hint_allowed_in_unrated_human_game(env, monkeypatch):
    patch_hint(monkeypatch)
    a, b = await register(env, "ua1"), await register(env, "ub1")
    g = (await env.client.post("/api/games", json={"mode": "open", "rated": False, "base_seconds": 300, "color": "white"}, headers=a["headers"])).json()
    await env.client.post(f"/api/games/{g['id']}/join", headers=b["headers"])
    assert (await env.client.post(f"/api/games/{g['id']}/hint", json={"level": 1}, headers=a["headers"])).status_code == 200
    # a fekete nem jön: nem kérhet tippet
    assert (await env.client.post(f"/api/games/{g['id']}/hint", json={"level": 1}, headers=b["headers"])).status_code == 409


async def test_hint_limit_and_rated_bot_becomes_unrated(env, monkeypatch):
    fake = patch_hint(monkeypatch)
    u = await register(env, "hl")
    g = await make_bot_game(env, u, rated=True)
    first = await env.client.post(f"/api/games/{g['id']}/hint", json={"level": 1}, headers=u["headers"])
    assert first.status_code == 200 and first.json()["now_unrated"] is True
    for _ in range(4):
        assert (await env.client.post(f"/api/games/{g['id']}/hint", json={"level": 2}, headers=u["headers"])).status_code == 200
    over = await env.client.post(f"/api/games/{g['id']}/hint", json={"level": 1}, headers=u["headers"])
    assert over.status_code == 429
    assert fake.await_count == 5  # a korláton túl az LLM/motor már nem hívódik
    assert (await env.client.get(f"/api/games/{g['id']}", headers=u["headers"])).json()["rated"] is False


async def test_invalid_hint_level_rejected(env):
    u = await register(env, "hv")
    g = await make_bot_game(env, u)
    assert (await env.client.post(f"/api/games/{g['id']}/hint", json={"level": 4}, headers=u["headers"])).status_code == 422


MOVES = ["e2e4", "e7e5", "g1f3", "b8c6"]


async def test_finish_pair_game_is_zero_sum_and_recorded(env):
    a, b = await register(env, "ea"), await register(env, "eb")
    g = (await env.client.post("/api/games", json={"mode": "open", "rated": True, "base_seconds": 300, "color": "white"}, headers=a["headers"])).json()
    await env.client.post(f"/api/games/{g['id']}/join", headers=b["headers"])
    await env.manager.finisher(g["id"], "1-0", "resign", MOVES)
    ma = (await env.client.get("/api/users/me", headers=a["headers"])).json()
    mb = (await env.client.get("/api/users/me", headers=b["headers"])).json()
    assert (ma["elo"], mb["elo"]) == (1220, 1180)  # K=40 mindkettőnél, egyenlő pont: ±20
    assert (ma["wins"], mb["losses"], ma["rated_games"]) == (1, 1, 1)
    hist = (await env.client.get("/api/users/me/games", headers=a["headers"])).json()
    assert hist[0]["outcome"] == "win" and hist[0]["elo_delta"] == 20 and hist[0]["opponent"] == "eb"
    assert g["id"] in env.queued  # az elemzés ütemezve lett
    analysis = await env.client.get(f"/api/games/{g['id']}/analysis", headers=a["headers"])
    assert analysis.json()["status"] == "pending"


async def test_unrated_game_changes_stats_but_not_elo(env):
    a, b = await register(env, "na"), await register(env, "nb")
    g = (await env.client.post("/api/games", json={"mode": "open", "rated": False, "base_seconds": 300, "color": "white"}, headers=a["headers"])).json()
    await env.client.post(f"/api/games/{g['id']}/join", headers=b["headers"])
    await env.manager.finisher(g["id"], "1/2-1/2", "agreement", MOVES)
    ma = (await env.client.get("/api/users/me", headers=a["headers"])).json()
    assert ma["elo"] == 1200 and ma["draws"] == 1 and ma["rated_games"] == 0


async def test_bot_win_is_capped(env):
    u = await register(env, "bw")
    g = await make_bot_game(env, u, rated=True, level="grandmaster")
    await env.manager.finisher(g["id"], "1-0", "checkmate", MOVES)
    assert (await env.client.get("/api/users/me", headers=u["headers"])).json()["elo"] == 1212  # felső korlát +12


async def test_short_game_gets_no_analysis(env):
    u = await register(env, "sg")
    g = await make_bot_game(env, u)
    await env.manager.finisher(g["id"], "0-1", "resign", ["e2e4"])
    assert env.queued == []
    async with env.session() as s:
        assert await s.scalar(select(Analysis).where(Analysis.game_id == g["id"])) is None
    assert (await env.client.get(f"/api/games/{g['id']}/analysis", headers=u["headers"])).status_code == 404


async def test_finishing_twice_does_not_double_count(env):
    u = await register(env, "dd")
    g = await make_bot_game(env, u, rated=True, level="intermediate")
    await env.manager.finisher(g["id"], "1-0", "checkmate", MOVES)
    await env.manager.finisher(g["id"], "1-0", "checkmate", MOVES)
    me = (await env.client.get("/api/users/me", headers=u["headers"])).json()
    assert me["wins"] == 1 and me["rated_games"] == 1
