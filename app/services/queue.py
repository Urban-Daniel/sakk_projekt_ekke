from arq.connections import RedisSettings, create_pool

from ..config import settings

_pool = None


def redis_settings() -> RedisSettings:
    return RedisSettings.from_dsn(settings.redis_url)


async def enqueue_analysis(game_id: str) -> None:
    global _pool
    if _pool is None:
        _pool = await create_pool(redis_settings())
    await _pool.enqueue_job("analyze_game_task", game_id, _job_id=f"analysis:{game_id}")
