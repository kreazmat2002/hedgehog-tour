import asyncpg

from app.config import settings


class DatabasePool:
    def __init__(self) -> None:
        self._pool: asyncpg.Pool | None = None

    async def connect(self, dsn: str) -> None:
        if self._pool is None:
            self._pool = await asyncpg.create_pool(dsn=dsn, min_size=2, max_size=10)

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

    @property
    def pool(self) -> asyncpg.Pool:
        if self._pool is None:
            raise RuntimeError("Пул подключений к PostgreSQL не инициализирован.")
        return self._pool


db = DatabasePool()


async def init_db_pool() -> None:
    await db.connect(settings.db_dsn)


async def close_db_pool() -> None:
    await db.close()


def get_pool() -> asyncpg.Pool:
    return db.pool
