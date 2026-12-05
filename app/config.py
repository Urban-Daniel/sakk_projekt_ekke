"""Központi beállítások, környezeti változókból."""
import os


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, str(default)))


class Settings:
    env = os.getenv("ENV", "development")
    database_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://chess:chess@db:5432/chess")
    redis_url = os.getenv("REDIS_URL", "redis://redis:6379/0")
    auto_create_tables = os.getenv("AUTO_CREATE_TABLES", "0") == "1"

    # Hitelesítés
    jwt_secret = os.getenv("JWT_SECRET", "change-me")
    access_ttl_min = _int("ACCESS_TOKEN_MINUTES", 15)
    refresh_ttl_days = _int("REFRESH_TOKEN_DAYS", 14)
    login_max_failures = _int("LOGIN_MAX_FAILURES", 5)
    login_lock_seconds = _int("LOGIN_LOCK_SECONDS", 600)

    # Stockfish
    stockfish_path = os.getenv("STOCKFISH_PATH", "/usr/games/stockfish")
    engine_pool_size = _int("ENGINE_POOL_SIZE", 4)
    engine_timeout_s = _int("ENGINE_TIMEOUT_S", 15)
    analysis_depth = _int("ANALYSIS_DEPTH", 14)
    hint_depth = _int("HINT_DEPTH", 16)
    book_path = os.getenv("BOOK_PATH", "")  # opcionális Polyglot (.bin) nyitókönyv

    # Játék
    reconnect_grace_s = _int("RECONNECT_GRACE_S", 45)
    max_hints_per_game = _int("MAX_HINTS_PER_GAME", 5)
    invite_ttl_s = _int("INVITE_TTL_S", 60)
    leaderboard_min_games = _int("LEADERBOARD_MIN_GAMES", 10)

    # LLM
    anthropic_api_key = os.getenv("ANTHROPIC_API_KEY", "")
    llm_model = os.getenv("LLM_MODEL", "claude-sonnet-5-5")


settings = Settings()

if settings.env == "production" and settings.jwt_secret == "change-me":
    raise RuntimeError("Éles üzemben a JWT_SECRET megadása kötelező.")
