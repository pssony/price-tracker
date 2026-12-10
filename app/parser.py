import re

import httpx
from bs4 import BeautifulSoup


class ParseError(Exception):
    """не удалось получить или разобрать страницу товара"""


def make_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=10,
        follow_redirects=True,
        headers={"User-Agent": "price-tracker-demo/1.0"},
    )


async def fetch_product(client: httpx.AsyncClient, url: str) -> tuple[str, float]:
    """возвращает (название, цена) со страницы товара"""
    try:
        resp = await client.get(url)
        resp.raise_for_status()
    except httpx.HTTPError as e:
        raise ParseError(f"Не удалось загрузить страницу: {e}") from e

    resp.encoding = "utf-8"  # иначе знак £ превращается в мусор
    soup = BeautifulSoup(resp.text, "html.parser")

    title_tag = soup.select_one("div.product_main h1")
    price_tag = soup.select_one("div.product_main p.price_color")
    if title_tag is None or price_tag is None:
        raise ParseError("На странице не нашлись название или цена")

    match = re.search(r"\d+(?:\.\d+)?", price_tag.get_text())
    if match is None:
        raise ParseError("Не удалось прочитать цену")
    return title_tag.get_text(strip=True), float(match.group())