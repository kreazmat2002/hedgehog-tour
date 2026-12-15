import asyncpg
from app.config import settings

pool: asyncpg.Pool | None = None


async def init_db_pool() -> None:
    global pool
    if pool is None:
        pool = await asyncpg.create_pool(dsn=settings.db_dsn, min_size=1, max_size=10)


async def close_db_pool() -> None:
    global pool
    if pool is not None:
        await pool.close()
        pool = None


def get_pool() -> asyncpg.Pool:
    if pool is None:
        raise RuntimeError("Database pool is not initialized")
    return pool