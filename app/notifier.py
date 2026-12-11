import logging

import httpx

from app import config

log = logging.getLogger(__name__)

async def send_telegram(text: str) -> None:
    if not config.TELEGRAM_TOKEN or not config.TELEGRAM_CHAT_ID:
        log.warning("Телеграм не настроен уведоление пропущено")
        return
    url = f"https://api.telegram.org/bot{config.TELEGRAM_TOKEN}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                url, json={"chat_id": config.TELEGRAM_CHAT_ID, "text": text}
            )
            resp.raise_for_status()
    except httpx.HTTPError as e:
        log.error("Не удалось отправить в Телеграм: %s", type(e).__name__)