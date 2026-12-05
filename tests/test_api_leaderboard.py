from sqlalchemy import update

from app.models import User
from tests.conftest import register


async def test_leaderboard_min_games_order_and_paging(env):
    users = [await register(env, f"p{i}") for i in range(5)]
    async with env.session() as s:
        # p0: 2000 Elo, 12 játszma; p1: 1500, 10; p2: 2500, 9 (kimarad); p3: 1800, 30; p4: 1000, 0 (kimarad)
        for u, elo, n in zip(users, (2000, 1500, 2500, 1800, 1000), (12, 10, 9, 30, 0)):
            await s.execute(update(User).where(User.id == u["id"]).values(elo=elo, rated_games=n))
        await s.commit()
    page1 = (await env.client.get("/api/leaderboard?page=1&per_page=2")).json()
    assert page1["total"] == 3 and page1["min_games"] == 10
    assert [(i["rank"], i["username"]) for i in page1["items"]] == [(1, "p0"), (2, "p3")]
    page2 = (await env.client.get("/api/leaderboard?page=2&per_page=2")).json()
    assert [(i["rank"], i["username"]) for i in page2["items"]] == [(3, "p1")]


async def test_empty_leaderboard(env):
    await register(env, "csak_en")
    data = (await env.client.get("/api/leaderboard")).json()
    assert data["items"] == [] and data["total"] == 0
