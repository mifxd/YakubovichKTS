from typing import Any
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
)
from app.base.accessor import BaseAccessor

class PostgresAccessor(BaseAccessor):
    def __init__(self, app):
        super().__init__(app)
        self.engine: AsyncEngine | None
        self.session: async_sessionmaker[AsyncSession] | None = None

    async def connect(self, *args: Any, **kwargs: Any) -> None:
        cfg = self.app.config.db

        url = f"postgresql+asyncpg://{cfg.user}:{cfg.password}@{cfg.host}:{cfg.port}/{cfg.name}"

        self.engine = create_async_engine(
            url=url,
            echo=False,
            future=True
        )
        self.session = async_sessionmaker(
            self.engine,
            expire_on_commit=False,
            class_=AsyncSession
        )
        print("Successfully connected to database")

    async def disconnect(self, *args: Any, **kwargs: Any) -> None:
        if self.engine:
            await self.engine.dispose()
            print("Disconnected from database")