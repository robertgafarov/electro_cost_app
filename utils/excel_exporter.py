from openpyxl import Workbook


def export_to_excel(data, filename: str):
    """data — список списков: [['Название', 'Произв.', ...], ...]"""
    wb = Workbook()
    ws = wb.active
    ws.title = "Смета"

    headers = [
        "Наименование",
        "Производитель",
        "Артикул",
        "Ед. изм",
        "Количество",
        "Цена",
        "Стоимость",
    ]
    ws.append(headers)

    for row in data:
        ws.append(row)

    wb.save(filename)
