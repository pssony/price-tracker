import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db import async_session
from app.models import PricePoint, Product
from app.parser import ParseError, fetch_product, make_client


log = logging.getLogger(__name__)


async def last_price(session, product_id: int) -> float | None:
    """Последняя записанная цена товара."""
    return await session.scalar(
        select(PricePoint.price)
        .where(PricePoint.product_id == product_id)
        .order_by(PricePoint.id.desc())
        .limit(1)
    )


async def add_product(url: str) -> Product | None:
    """Добавляет товар и первую цену. None, если такой уже есть."""
    async with make_client() as client:
        title, price = await fetch_product(client, url)

    async with async_session() as session:
        if await session.scalar(select(Product.id).where(Product.url == url)):
            return None

        product = Product(url=url, title=title)
        session.add(product)
        try:
            await session.flush()
            session.add(PricePoint(product_id=product.id, price=price))
            await session.commit()
        except IntegrityError:
            # Предварительная проверка не защищает от параллельной вставки.
            await session.rollback()
            return None
        return product


async def check_all() -> list[dict]:
    """Перепроверяет все товары, возвращает те, у которых цена изменилась."""
    changes = []
    async with make_client() as client, async_session() as session:
        products = (await session.scalars(select(Product))).all()
        for product in products:
            old = await last_price(session, product.id)
            try:
                _, new = await fetch_product(client, product.url)
            except ParseError as exc:
                log.warning("Не удалось проверить товар %s: %s", product.id, exc)
                continue

            session.add(PricePoint(product_id=product.id, price=new))
            await session.commit()
            if old is not None and new != old:
                changes.append(
                    {"id": product.id, "title": product.title, "old": old, "new": new}
                )
            await asyncio.sleep(0.5)
    return changes


async def get_history(product_id: int) -> tuple[Product, list[PricePoint]] | None:
    """Товар и его история цен. None, если товара нет."""
    async with async_session() as session:
        product = await session.get(Product, product_id)
        if product is None:
            return None
        points = (
            await session.scalars(
                select(PricePoint)
                .where(PricePoint.product_id == product_id)
                .order_by(PricePoint.id)
            )
        ).all()
        return product, list(points)
