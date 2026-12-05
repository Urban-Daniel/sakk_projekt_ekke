from tests.conftest import register, set_online


async def befriend(env, a, b):
    r = await env.client.post("/api/friends/requests", json={"username": b["name"]}, headers=a["headers"])
    assert r.status_code == 201, r.text
    incoming = (await env.client.get("/api/friends", headers=b["headers"])).json()["incoming"]
    r = await env.client.post(f"/api/friends/requests/{incoming[0]['id']}/respond", json={"accept": True}, headers=b["headers"])
    assert r.status_code == 200


async def test_request_accept_and_list(env):
    a, b = await register(env, "aaa"), await register(env, "bbb")
    await befriend(env, a, b)
    lst = (await env.client.get("/api/friends", headers=a["headers"])).json()
    assert [f["username"] for f in lst["friends"]] == ["bbb"] and lst["friends"][0]["status"] == "offline"


async def test_presence_status_transitions(env):
    a, b = await register(env, "pa"), await register(env, "pb")
    await befriend(env, a, b)
    await set_online(env, b)
    assert (await env.client.get("/api/friends", headers=a["headers"])).json()["friends"][0]["status"] == "online"
    await env.redis.set(f"ingame:{b['id']}", "1")
    assert (await env.client.get("/api/friends", headers=a["headers"])).json()["friends"][0]["status"] == "in_game"


async def test_cannot_request_self_or_duplicate(env):
    a, b = await register(env, "sa"), await register(env, "sb")
    assert (await env.client.post("/api/friends/requests", json={"username": "sa"}, headers=a["headers"])).status_code == 400
    await env.client.post("/api/friends/requests", json={"username": "sb"}, headers=a["headers"])
    assert (await env.client.post("/api/friends/requests", json={"username": "sb"}, headers=a["headers"])).status_code == 409


async def test_decline_then_resend_and_cancel(env):
    a, b = await register(env, "da"), await register(env, "db")
    await env.client.post("/api/friends/requests", json={"username": "db"}, headers=a["headers"])
    req = (await env.client.get("/api/friends", headers=b["headers"])).json()["incoming"][0]
    await env.client.post(f"/api/friends/requests/{req['id']}/respond", json={"accept": False}, headers=b["headers"])
    assert (await env.client.post("/api/friends/requests", json={"username": "db"}, headers=a["headers"])).status_code == 201
    out = (await env.client.get("/api/friends", headers=a["headers"])).json()["outgoing"][0]
    assert (await env.client.delete(f"/api/friends/requests/{out['id']}", headers=a["headers"])).status_code == 204
    assert (await env.client.get("/api/friends", headers=a["headers"])).json()["outgoing"] == []


async def test_blocked_user_cannot_request_or_invite(env):
    a, b = await register(env, "ba"), await register(env, "bb")
    await befriend(env, a, b)
    await env.client.post("/api/friends/block", json={"username": "bb"}, headers=a["headers"])
    assert (await env.client.get("/api/friends", headers=a["headers"])).json()["friends"] == []
    assert (await env.client.post("/api/friends/requests", json={"username": "ba"}, headers=b["headers"])).status_code == 403
    await set_online(env, a)
    assert (await env.client.post("/api/friends/invites", json={"username": "ba"}, headers=b["headers"])).status_code == 403
    # a blokkolt fél az általa blokkoló játékának sem tud csatlakozni
    g = (await env.client.post("/api/games", json={"mode": "open", "base_seconds": 300}, headers=a["headers"])).json()
    assert (await env.client.post(f"/api/games/{g['id']}/join", headers=b["headers"])).status_code == 403
    assert g["id"] not in [x["id"] for x in (await env.client.get("/api/games/open", headers=b["headers"])).json()]


async def test_unblock_allows_requests_again(env):
    a, b = await register(env, "ua"), await register(env, "ub")
    await env.client.post("/api/friends/block", json={"username": "ub"}, headers=a["headers"])
    assert (await env.client.delete("/api/friends/block/ub", headers=a["headers"])).status_code == 204
    assert (await env.client.post("/api/friends/requests", json={"username": "ua"}, headers=b["headers"])).status_code == 201


async def test_invite_rules(env):
    a, b, c = await register(env, "ia"), await register(env, "ib"), await register(env, "ic")
    await befriend(env, a, b)
    body = {"username": "ib", "base_seconds": 300, "inc_seconds": 3, "rated": False}
    assert (await env.client.post("/api/friends/invites", json=body, headers=a["headers"])).status_code == 409  # offline
    await set_online(env, b)
    await env.redis.set(f"ingame:{b['id']}", "1")
    assert (await env.client.post("/api/friends/invites", json=body, headers=a["headers"])).status_code == 409  # játékban
    await env.redis.delete(f"ingame:{b['id']}")
    assert (await env.client.post("/api/friends/invites", json={**body, "username": "ic"}, headers=a["headers"])).status_code == 403  # nem barát
    r = await env.client.post("/api/friends/invites", json=body, headers=a["headers"])
    assert r.status_code == 201 and r.json()["expires_in"] == 60


async def test_invite_accept_creates_active_game_and_expiry(env):
    a, b = await register(env, "xa"), await register(env, "xb")
    await befriend(env, a, b)
    await set_online(env, b)
    inv = (await env.client.post("/api/friends/invites", json={"username": "xb", "base_seconds": 300, "inc_seconds": 2, "rated": True}, headers=a["headers"])).json()
    # nem a címzett nem fogadhatja el
    assert (await env.client.post(f"/api/friends/invites/{inv['invite_id']}/respond", json={"accept": True}, headers=a["headers"])).status_code == 403
    # a hibás elfogadási kísérlet nem égeti el a meghívót
    r = await env.client.post(f"/api/friends/invites/{inv['invite_id']}/respond", json={"accept": True}, headers=b["headers"])
    assert r.status_code == 200 and r.json()["accepted"]
    game = (await env.client.get(f"/api/games/{r.json()['game_id']}", headers=a["headers"])).json()
    assert game["status"] == "active" and game["rated"] and {game["white_id"], game["black_id"]} == {a["id"], b["id"]}
    # lejárt / már felhasznált meghívó
    assert (await env.client.post(f"/api/friends/invites/{inv['invite_id']}/respond", json={"accept": True}, headers=b["headers"])).status_code == 410


async def test_invite_decline(env):
    a, b = await register(env, "ya"), await register(env, "yb")
    await befriend(env, a, b)
    await set_online(env, b)
    inv = (await env.client.post("/api/friends/invites", json={"username": "yb"}, headers=a["headers"])).json()
    r = await env.client.post(f"/api/friends/invites/{inv['invite_id']}/respond", json={"accept": False}, headers=b["headers"])
    assert r.json() == {"accepted": False}
