import os

from dotenv import load_dotenv

load_dotenv()

TELEGRAM_TOKEN= os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID= os.getenv("TELEGRAM_CHAT_ID", "")
CHECK_INTERVAL_MINUTES= int(os.getenv("CHECK_INTERVAL_MINUTES", ""))
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///prices.db")