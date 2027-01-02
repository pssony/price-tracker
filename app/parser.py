import re
from urllib.parse import urljoin, urlsplit

import httpx
from bs4 import BeautifulSoup


ALLOWED_HOSTS = frozenset({"books.toscrape.com"})
MAX_REDIRECTS = 3


class ParseError(Exception):
    """Не удалось получить или разобрать страницу товара."""


def _validate_target(url: str) -> None:
    """Разрешает только HTTPS URL учебного сайта, включая каждый redirect."""
    try:
        parsed = urlsplit(url)
        hostname = (parsed.hostname or "").rstrip(".").lower()
        port = parsed.port
    except ValueError as exc:
        raise ParseError("Некорректный адрес страницы") from exc

    if (
        parsed.scheme.lower() != "https"
        or hostname not in ALLOWED_HOSTS
        or port not in (None, 443)
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise ParseError("Поддерживаются только HTTPS-ссылки books.toscrape.com")


def make_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=10,
        follow_redirects=False,
        headers={"User-Agent": "price-tracker-demo/1.0"},
    )


async def fetch_product(client: httpx.AsyncClient, url: str) -> tuple[str, float]:
    """Возвращает (название, цена) со страницы товара."""
    current_url = url

    for redirect_count in range(MAX_REDIRECTS + 1):
        _validate_target(current_url)

        try:
            resp = await client.get(current_url, follow_redirects=False)
            if resp.is_redirect:
                location = resp.headers.get("location")
                if not location:
                    raise ParseError("Сервер вернул перенаправление без адреса")
                if redirect_count == MAX_REDIRECTS:
                    raise ParseError("Слишком много перенаправлений")
                current_url = urljoin(str(resp.url), location)
                continue
            resp.raise_for_status()
        except ParseError:
            raise
        except httpx.HTTPError as exc:
            raise ParseError(f"Не удалось загрузить страницу: {exc}") from exc

        break
    else:
        raise ParseError("Слишком много перенаправлений")

    resp.encoding = "utf-8"
    soup = BeautifulSoup(resp.text, "html.parser")

    title_tag = soup.select_one("div.product_main h1")
    price_tag = soup.select_one("div.product_main p.price_color")
    if title_tag is None or price_tag is None:
        raise ParseError("На странице не нашлись название или цена")

    match = re.search(r"\d+(?:\.\d+)?", price_tag.get_text())
    if match is None:
        raise ParseError("Не удалось прочитать цену")

    return title_tag.get_text(strip=True), float(match.group())
