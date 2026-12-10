import asyncio

from sqlalchemy import select

from app.db import async_session
from app.models import PricePoint, Product
from app.parser import ParseError, fetch_product, make_client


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
        if await session.scalar(select(Product).where(Product.url == url)):
            return None
        product = Product(url=url, title=title)
        session.add(product)
        await session.flush()  # даёт product.id до commit
        session.add(PricePoint(product_id=product.id, price=price))
        await session.commit()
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
            except ParseError:
                continue  # один сломанный товар не должен останавливать остальных
            session.add(PricePoint(product_id=product.id, price=new))
            # Коммитим сразу: блокировка записи в SQLite держится миллисекунды,
            # а не всё время обхода с сетевыми запросами.
            # Объекты product после commit живы, потому что в db.py стоит expire_on_commit=False.
            await session.commit()
            if old is not None and new != old:
                changes.append(
                    {"id": product.id, "title": product.title, "old": old, "new": new}
                )
            await asyncio.sleep(0.5)  # не долбим сайт запросами
    return changes