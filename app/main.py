from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl, field_validator
from sqlalchemy import select
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app import service, config
from app.db import async_session, init_db
from app.models import PricePoint, Product
from app.parser import ParseError
from app.jobs import scheduled_check

logging.basicConfig(level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        scheduled_check,
        "interval",
        minutes=config.CHECK_INTERVAL_MINUTES,
        max_instances=1,
        coalesce=True
    )
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(title="Price Tracker", lifespan=lifespan)
ALLOWED_HOSTS = {"books.toscrape.com"}


class ProductIn(BaseModel):
    url: HttpUrl

    @field_validator("url")
    @classmethod
    def only_allowed_hosts(cls, v: HttpUrl) -> HttpUrl:
        # ValueError в валидаторе FastAPI сам превратит в ответ 422
        if v.host not in ALLOWED_HOSTS:
            raise ValueError("Пока поддерживается только books.toscrape.com")
        return v

@app.post("/products", status_code=201)
async def add_product(data: ProductIn):
    """Добавить товар по ссылке."""
    try:
        product = await service.add_product(str(data.url))
    except ParseError as e:
        raise HTTPException(status_code=422, detail=str(e))
    if product is None:
        raise HTTPException(status_code=409, detail="Этот товар уже отслеживается")
    return {"id": product.id, "title": product.title}


@app.get("/products")
async def list_products():
    """Все товары с текущей ценой."""
    async with async_session() as session:
        products = (await session.scalars(select(Product))).all()
        # Для демо хватает запроса на каждый товар. Для больших объёмов нужен JOIN.
        return [
            {
                "id": p.id,
                "title": p.title,
                "url": p.url,
                "price": await service.last_price(session, p.id),
            }
            for p in products
        ]


@app.get("/products/{product_id}/history")
async def history(product_id: int):
    """История цен товара."""
    async with async_session() as session:
        if await session.get(Product, product_id) is None:
            raise HTTPException(status_code=404, detail="Товар не найден")
        points = (
            await session.scalars(
                select(PricePoint)
                .where(PricePoint.product_id == product_id)
                .order_by(PricePoint.id)
            )
        ).all()
    return [{"price": p.price, "checked_at": p.checked_at} for p in points]


@app.post("/check")
async def check():
    """Перепроверить все цены. Вернёт список изменений."""
    return {"changes": await service.check_all()}