from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

engine = create_async_engine("sqlite+aiosqlite:///prices.db")
async_session = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def init_db():
    """создает таблицы, если их ещё нет"""
    from app import models  # noqa: F401  (импорт нужен, чтобы модели зарегистрировались)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)