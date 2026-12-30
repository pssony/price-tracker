from pathlib import Path

import httpx
import pytest

from app.parser import ParseError, fetch_product

FIXTURE = Path(__file__).parent / "fixtures" / "book.html"


def client_returning(status: int, content: bytes) -> httpx.AsyncClient:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, content=content)

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_parser_real_page():
    client = client_returning(200, FIXTURE.read_bytes())
    title, price = await fetch_product(client, "https://books.toscrape.com/x")
    assert title == "A Light in the Attic"
    assert price == 51.77


async def test_page_without_product_block():
    client = client_returning(200, b"<html><h1>Home</h1><p class='price_color'>1.0</p></html>")
    with pytest.raises(ParseError):
        await fetch_product(client, "https://books.toscrape.com/")


async def test_http_error_becomes_parse_error():
    client = client_returning(404, b"not found")
    with pytest.raises(ParseError):
        await fetch_product(client, "https://books.toscrape.com/missing")


async def test_http_url_is_rejected_before_request():
    client = client_returning(200, FIXTURE.read_bytes())
    with pytest.raises(ParseError, match="HTTPS"):
        await fetch_product(client, "http://books.toscrape.com/x")
    await client.aclose()


async def test_redirect_to_external_host_is_rejected():
    requested_urls = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested_urls.append(str(request.url))
        return httpx.Response(
            302,
            headers={"Location": "https://example.com/steal"},
            request=request,
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    with pytest.raises(ParseError, match="books.toscrape.com"):
        await fetch_product(client, "https://books.toscrape.com/redirect")
    assert requested_urls == ["https://books.toscrape.com/redirect"]
    await client.aclose()
