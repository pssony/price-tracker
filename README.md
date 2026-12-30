# Price Tracker

Сервис отслеживания цен на FastAPI. Добавляешь ссылку на товар, он запоминает цену, хранит историю, раз в заданный интервал сам перепроверяет цены и пишет в Telegram, если цена изменилась.

> Парсится учебный сайт [books.toscrape.com](https://books.toscrape.com/), созданный специально для тренировки. Реальные маркетплейсы без официального API проект не трогает.

![Swagger UI](docs/screenshot.png)

## Возможности

- Добавление товара по ссылке, повторное добавление отклоняется (409)
- История цен с датами
- Ручная и автоматическая (APScheduler) проверка цен
- Уведомления в Telegram при изменении цены
- Выгрузка истории в CSV и Excel
- Защита: принимаются только ссылки с разрешённых доменов
- Тесты на pytest (парсер на сохранённой странице, API через тестовый клиент)

## Стек

Python, FastAPI, SQLAlchemy 2 (async), SQLite, httpx, BeautifulSoup, APScheduler, openpyxl, pytest.

## Запуск

```bash
git clone https://github.com/pssony/price-tracker.git
cd price-tracker
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env        # Linux/macOS: cp .env.example .env
uvicorn app.main:app --reload
```

Документация API: http://127.0.0.1:8000/docs

## Настройки (.env)

| Переменная | Описание |
|---|---|
| `TELEGRAM_TOKEN` | токен бота от @BotFather |
| `TELEGRAM_CHAT_ID` | id чата, куда слать уведомления |
| `CHECK_INTERVAL_MINUTES` | как часто проверять цены (по умолчанию 60) |
| `DATABASE_URL` | адрес базы (по умолчанию файл `prices.db`) |

Без Telegram-настроек сервис работает, просто не шлёт уведомления.

## Эндпоинты

| Метод | Путь | Что делает |
|---|---|---|
| POST | `/products` | добавить товар по ссылке |
| GET | `/products` | список товаров с текущей ценой |
| GET | `/products/{id}/history` | история цен (JSON) |
| GET | `/products/{id}/history.csv` | история в CSV |
| GET | `/products/{id}/history.xlsx` | история в Excel |
| POST | `/check` | перепроверить все цены, вернуть изменения |

## Тесты

```bash
pytest -v
```

## Docker

В репозитории есть `Dockerfile`. База хранится в томе `/data`, чтобы история переживала пересоздание контейнера.