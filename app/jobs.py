import logging

from app import service
from app.notifier import send_telegram

log = logging.getLogger(__name__)


async def scheduled_check() -> None:
    """чек цен и сообщить о изменениях"""
    changes = await service.check_all()
    if not changes:
        log.info("Проверка завершена, цены не менялись")
        return

    lines = [f"{c['title']}: {c['old']} → {c['new']} £" for c in changes]
    await send_telegram("Цены изменились:\n" + "\n".join(lines))