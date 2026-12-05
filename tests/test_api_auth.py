from tests.conftest import register


async def test_register_login_me(env):
    u = await register(env, "anna")
    r = await env.client.post("/api/auth/login", json={"username": "ANNA", "password": "jelszo-12345"})
    assert r.status_code == 200 and "access_token" in r.json()
    me = await env.client.get("/api/users/me", headers=u["headers"])
    assert me.json()["elo"] == 1200 and me.json()["wins"] == 0


async def test_duplicate_username_case_insensitive(env):
    await register(env, "bela")
    r = await env.client.post("/api/auth/register", json={"username": "BELA", "password": "masik-jelszo-1"})
    assert r.status_code == 409


async def test_weak_input_rejected(env):
    r = await env.client.post("/api/auth/register", json={"username": "x", "password": "rovid"})
    assert r.status_code == 422
    r = await env.client.post("/api/auth/register", json={"username": "ok_nev", "password": "rovid"})
    assert r.status_code == 422


async def test_wrong_password_then_lockout(env):
    await register(env, "cili")
    for _ in range(5):
        r = await env.client.post("/api/auth/login", json={"username": "cili", "password": "rossz-jelszo-1"})
        assert r.status_code == 401
    # a korlát után a helyes jelszó is 429-et kap
    r = await env.client.post("/api/auth/login", json={"username": "cili", "password": "jelszo-12345"})
    assert r.status_code == 429


async def test_refresh_rotates_and_old_token_dies(env):
    u = await register(env, "dani")
    old = u["tokens"]["refresh_token"]
    r = await env.client.post("/api/auth/refresh", json={"refresh_token": old})
    assert r.status_code == 200
    new = r.json()["refresh_token"]
    assert new != old
    assert (await env.client.post("/api/auth/refresh", json={"refresh_token": old})).status_code == 401
    assert (await env.client.post("/api/auth/refresh", json={"refresh_token": new})).status_code == 200


async def test_logout_revokes_refresh(env):
    u = await register(env, "emma")
    rt = u["tokens"]["refresh_token"]
    assert (await env.client.post("/api/auth/logout", json={"refresh_token": rt})).status_code == 204
    assert (await env.client.post("/api/auth/refresh", json={"refresh_token": rt})).status_code == 401


async def test_protected_routes_need_valid_token(env):
    assert (await env.client.get("/api/users/me")).status_code == 401
    bad = {"Authorization": "Bearer szemet"}
    assert (await env.client.get("/api/users/me", headers=bad)).status_code == 401


async def test_no_raw_secrets_in_database(env):
    from sqlalchemy import select
    from app.models import RefreshToken, User

    u = await register(env, "fanni")
    async with env.session() as s:
        user = await s.scalar(select(User).where(User.username == "fanni"))
        tokens = (await s.scalars(select(RefreshToken))).all()
    assert "jelszo-12345" not in user.password_hash
    assert all(t.token_hash != u["tokens"]["refresh_token"] for t in tokens)
