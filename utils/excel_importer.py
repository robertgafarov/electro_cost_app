# utils/excel_importer.py
import logging
from pathlib import Path
from typing import List, Tuple
from openpyxl import load_workbook
from models.component import Component

logger = logging.getLogger("ElectroSmeta.Utils.ExcelImport")

REQUIRED_COLUMNS = ["name", "article", "unit", "price"]
OPTIONAL_COLUMNS = ["manufacturer", "category", "internal_id", "description"]


def import_components_from_excel(file_path: str) -> Tuple[List[Component], List[str]]:
    """
    Импортирует компоненты из Excel-файла.
    Возвращает: (список успешных компонентов, список ошибок)
    """
    components = []
    errors = []

    try:
        wb = load_workbook(file_path, read_only=True, data_only=True)
        ws = wb.active

        # Читаем первую строку (заголовки)
        headers = []
        start_col = 0

        # Находим первую колонку с заголовком (пропускаем номера строк)
        for col_idx, cell in enumerate(ws[1]):
            val = str(cell.value).strip().lower() if cell.value else ""
            if val in REQUIRED_COLUMNS or val in OPTIONAL_COLUMNS:
                if not headers:  # Запоминаем где начинаются заголовки
                    start_col = col_idx
                headers.append(val)
            elif headers:  # Если уже начали читать заголовки и встретили пустую
                headers.append(val)

        if not headers:
            errors.append("Не найдены заголовки колонок. Проверьте файл.")
            wb.close()
            return components, errors

        logger.debug(f"Заголовки ({len(headers)}): {headers}")
        logger.debug(f"Начинаем с колонки: {start_col + 1}")

        # Читаем данные (пропускаем первую строку с заголовками)
        for row_idx, row in enumerate(
            ws.iter_rows(min_row=2, values_only=True), start=2
        ):
            # Пропускаем полностью пустые строки
            if all(cell is None for cell in row):
                continue

            # Создаём словарь из заголовков и значений
            data = {}
            for col_idx, header in enumerate(headers):
                data_idx = start_col + col_idx
                if data_idx < len(row) and row[data_idx] is not None:
                    data[header] = row[data_idx]
                elif header in REQUIRED_COLUMNS:
                    errors.append(
                        f"Строка {row_idx}: отсутствует обязательное поле '{header}'"
                    )
                    break

            # Если есть ошибки в строке — пропускаем
            if any(f"Строка {row_idx}:" in err for err in errors):
                continue

            try:
                # Проверка обязательных полей
                missing = [col for col in REQUIRED_COLUMNS if not data.get(col)]
                if missing:
                    errors.append(f"Строка {row_idx}: нет полей {missing}")
                    continue

                comp = Component(
                    id=None,
                    name=str(data["name"]).strip(),
                    manufacturer=str(data.get("manufacturer") or "").strip() or None,
                    category=str(data.get("category") or "").strip() or None,
                    article=str(data["article"]).strip(),
                    internal_id=str(data.get("internal_id") or "").strip() or None,
                    unit=str(data["unit"]).strip(),
                    price=float(data["price"]),
                    description=str(data.get("description") or "").strip() or None,
                )
                components.append(comp)

            except ValueError as e:
                errors.append(
                    f"Строка {row_idx}: ошибка формата цены '{data.get('price')}' — {e}"
                )
            except Exception as e:
                errors.append(f"Строка {row_idx}: {str(e)}")

        wb.close()
        logger.info(
            f"Импорт: прочитано {len(components)} компонентов, ошибок: {len(errors)}"
        )

    except Exception as e:
        logger.error(f"Ошибка чтения файла: {e}")
        errors.append(f"Не удалось открыть файл: {e}")

    return components, errors
