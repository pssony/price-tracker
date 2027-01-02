import os

from dotenv import load_dotenv

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

try:
    CHECK_INTERVAL_MINUTES = int(os.getenv("CHECK_INTERVAL_MINUTES", "60"))
except ValueError as exc:
    raise ValueError("CHECK_INTERVAL_MINUTES must be a positive integer") from exc

if CHECK_INTERVAL_MINUTES <= 0:
    raise ValueError("CHECK_INTERVAL_MINUTES must be a positive integer")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///prices.db")
