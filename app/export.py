import csv
import io

from openpyxl import Workbook

from app.models import PricePoint


def history_to_csv(points: list[PricePoint]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(["checked_at", "price"])
    for p in points:
        writer.writerow([p.checked_at.strftime("%Y-%m-%d %H:%M:%S"), p.price])
    # \ufeff (BOM) говорит Excel, что файл в UTF-8
    return "\ufeff" + buf.getvalue()


def history_to_xlsx(title: str, points: list[PricePoint]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "History"
    ws.append([title])  # первая строка: название товара
    ws.append(["Дата проверки (UTC)", "Цена"])
    for p in points:
        # tzinfo убираем: openpyxl не принимает даты с часовым поясом
        ws.append([p.checked_at.replace(tzinfo=None), p.price])
    ws.column_dimensions["A"].width = 25
    ws.column_dimensions["B"].width = 12

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()