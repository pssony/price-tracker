from contextlib import asynccontextmanager
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, HttpUrl, field_validator
from sqlalchemy import select

from app import config, service
from app.db import async_session, init_db
from app.export import history_to_csv, history_to_xlsx
from app.jobs import scheduled_check
from app.models import PricePoint, Product
from app.parser import ParseError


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
        coalesce=True,
    )
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(title="Price Tracker", lifespan=lifespan)


class ProductIn(BaseModel):
    url: HttpUrl

    @field_validator("url")
    @classmethod
    def only_allowed_hosts(cls, value: HttpUrl) -> HttpUrl:
        if value.scheme != "https" or value.host != "books.toscrape.com":
            raise ValueError("Поддерживаются только HTTPS-ссылки books.toscrape.com")
        if value.port not in (None, 443):
            raise ValueError("Поддерживается только стандартный HTTPS-порт")
        return value


@app.post("/products", status_code=201)
async def add_product(data: ProductIn):
    """Добавить товар по ссылке."""
    try:
        product = await service.add_product(str(data.url))
    except ParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if product is None:
        raise HTTPException(status_code=409, detail="Этот товар уже отслеживается")
    return {"id": product.id, "title": product.title}


@app.get("/products")
async def list_products():
    """Все товары с текущей ценой."""
    latest_price = (
        select(PricePoint.price)
        .where(PricePoint.product_id == Product.id)
        .order_by(PricePoint.id.desc())
        .limit(1)
        .scalar_subquery()
    )
    async with async_session() as session:
        rows = (await session.execute(select(Product, latest_price))).all()
        return [
            {
                "id": product.id,
                "title": product.title,
                "url": product.url,
                "price": price,
            }
            for product, price in rows
        ]


@app.get("/products/{product_id}/history")
async def history(product_id: int):
    """История цен товара."""
    result = await service.get_history(product_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Товар не найден")
    _, points = result
    return [{"price": point.price, "checked_at": point.checked_at} for point in points]


@app.get("/products/{product_id}/history.csv")
async def history_csv(product_id: int):
    """История цен в CSV."""
    result = await service.get_history(product_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Товар не найден")
    _, points = result
    return Response(
        content=history_to_csv(points).encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="history_{product_id}.csv"'},
    )


@app.get("/products/{product_id}/history.xlsx")
async def history_xlsx(product_id: int):
    """История цен в Excel."""
    result = await service.get_history(product_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Товар не найден")
    product, points = result
    return Response(
        content=history_to_xlsx(product.title, points),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="history_{product_id}.xlsx"'},
    )


@app.post("/check")
async def check():
    """Перепроверить все цены. Вернёт список изменений."""
    return {"changes": await service.check_all()}
