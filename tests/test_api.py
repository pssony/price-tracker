URL = "https://books.toscrape.com/catalogue/test-book_1/index.html"


async def test_add_product(client, fake_site):
    resp = await client.post("/products", json={"url": URL})
    assert resp.status_code == 201
    assert resp.json()["title"] == "Test Book"


async def test_add_duplicate(client, fake_site):
    await client.post("/products", json={"url": URL})
    resp = await client.post("/products", json={"url": URL})
    assert resp.status_code == 409


async def test_foreign_domain_rejected(client, fake_site):
    resp = await client.post("/products", json={"url": "https://evil.example.com/x"})
    assert resp.status_code == 422


async def test_unparsable_page(client, fake_site):
    # домен разрешён, но fake_site такой страницы не знает -> ParseError -> 422
    resp = await client.post(
        "/products", json={"url": "https://books.toscrape.com/catalogue/nope/index.html"}
    )
    assert resp.status_code == 422


async def test_list_shows_current_price(client, fake_site):
    await client.post("/products", json={"url": URL})
    resp = await client.get("/products")
    assert resp.json()[0]["price"] == 10.0


async def test_history_of_missing_product(client):
    resp = await client.get("/products/999/history")
    assert resp.status_code == 404


async def test_check_without_changes(client, fake_site):
    await client.post("/products", json={"url": URL})
    resp = await client.post("/check")
    assert resp.json() == {"changes": []}


async def test_check_detects_price_change(client, fake_site):
    await client.post("/products", json={"url": URL})
    fake_site[URL] = 12.5  # "на сайте цена выросла"

    resp = await client.post("/check")
    changes = resp.json()["changes"]
    assert len(changes) == 1
    assert changes[0]["old"] == 10.0
    assert changes[0]["new"] == 12.5

    # в истории теперь две точки: добавление и проверка
    history = (await client.get("/products/1/history")).json()
    assert [p["price"] for p in history] == [10.0, 12.5]

async def test_history_csv(client, fake_site):
    await client.post("/products", json={"url": URL})
    resp = await client.get("/products/1/history.csv")
    assert resp.status_code == 200
    assert "attachment" in resp.headers["content-disposition"]
    lines = resp.text.lstrip("\ufeff").splitlines()
    assert lines[0] == "checked_at;price"
    assert lines[1].endswith(";10.0")


async def test_history_xlsx(client, fake_site):
    await client.post("/products", json={"url": URL})
    resp = await client.get("/products/1/history.xlsx")
    assert resp.status_code == 200
    # любой xlsx это zip-архив, а zip начинается с байтов PK
    assert resp.content[:2] == b"PK"


async def test_export_missing_product(client):
    assert (await client.get("/products/999/history.csv")).status_code == 404
    assert (await client.get("/products/999/history.xlsx")).status_code == 404