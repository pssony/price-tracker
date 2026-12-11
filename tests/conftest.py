import os
import tempfile
from pathlib import Path

_tmp_dir = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///" + (Path(_tmp_dir) / "test.db").as_posix()

import httpx #noqa: E402
import pytest #noqa: E402
import pytest_asyncio #noqa: E402

from app.db import Base, engine #noqa: E402
from app.main import app #noqa: E402
from app.parser import ParseError #noqa: E402

@pytest_asyncio.fixture(autouse=True)
async def clean_db():
    from app import models

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield

    await engine.dispose()


@pytest_asyncio.fixture
async def client():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.fixture
def fake_site(monkeypatch):
    prices = {"https://books.toscrape.com/catalogue/test-book_1/index.html": 10.0}

    async def fake_fetch(client, url):
        if url not in prices:
            raise ParseError("Страница не найдена")
        return "Test Book", prices[url]
    monkeypatch.setattr("app.service.fetch_product", fake_fetch)
    return prices