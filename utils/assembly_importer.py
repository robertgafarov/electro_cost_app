import logging
from typing import Tuple, List, Optional, Dict
from openpyxl import load_workbook
from models.assembly import Assembly, AssemblyItem
from models.component import Component

logger = logging.getLogger("ElectroSmeta.Utils.AssemblyImport")


def import_assembly_from_excel(file_path: str, components_db: List[Component]) -> Tuple[
    List[AssemblyItem],  # Готовые позиции (из каталога)
    List[Dict],  # Новые компоненты (требуют создания)
    List[str],  # Ошибки
]:
    """
    Импортирует сборку из Excel-файла.
    Возвращает: (готовые_items, новые_компоненты, ошибки)
    """
    errors = []
    warnings = []
    ready_items = []
    new_components = []

    # Для отслеживания дубликатов в самом файле
    processed_articles = set()

    try:
        wb = load_workbook(file_path, read_only=True, data_only=True)
        ws = wb.active

        # === Проверка формата ===
        title_cell = ws["A1"].value
        if not title_cell or "СБОРКА:" not in str(title_cell):
            errors.append("Неверный формат файла.")
            wb.close()
            return [], [], errors

        # === Ищем заголовки таблицы ===
        headers_row_idx = None
        for row in ws.iter_rows(min_row=1, max_row=10, values_only=False):
            if row[0].value == "№" and row[1].value == "Компонент":
                headers_row_idx = row[0].row
                break

        if not headers_row_idx:
            errors.append("Не найдена таблица компонентов")
            wb.close()
            return [], [], errors

        # === 4. Читаем данные ===
        row_num = headers_row_idx
        for row in ws.iter_rows(min_row=headers_row_idx + 1, values_only=True):
            row_num += 1

            if all(cell is None or str(cell).strip() == "" for cell in row):
                continue

            if any(cell and "ИТОГО" in str(cell).upper() for cell in row):
                break

            # Извлекаем ВСЕ нужные поля по индексам столбцов
            comp_name = row[1] if len(row) > 1 else None
            comp_article = row[2] if len(row) > 2 else None
            category = row[3] if len(row) > 3 else None
            unit = row[4] if len(row) > 4 else None
            quantity = row[5] if len(row) > 5 else None
            price = row[6] if len(row) > 6 else None

            if not comp_name or not comp_article:
                continue

            article_clean = str(comp_article).strip()
            if article_clean.lower() in processed_articles:
                continue
            processed_articles.add(article_clean.lower())

            # Ищем в каталоге
            comp = next(
                (
                    c
                    for c in components_db
                    if c.article.strip().lower() == article_clean.lower()
                ),
                None,
            )

            if comp:
                try:
                    qty = float(quantity) if quantity else 1.0
                    ready_items.append(
                        AssemblyItem(
                            id=None,
                            assembly_id=0,
                            component_id=comp.id,
                            quantity=qty,
                            component=comp,
                        )
                    )
                except (ValueError, TypeError):
                    pass
            else:
                # ✅ ТЕПЕРЬ СОХРАНЯЕМ ВСЕ ДАННЫЕ ИЗ EXCEL
                new_components.append(
                    {
                        "name": str(comp_name).strip(),
                        "article": article_clean,
                        "category": str(category).strip() if category else "",
                        "manufacturer": "",  # В Excel нет колонки производителя, оставим пустым
                        "unit": str(unit).strip() if unit else "шт",
                        "price": float(price) if price else 0.0,
                        "quantity": float(quantity) if quantity else 1.0,
                    }
                )
                logger.info(
                    f"🆕 Новый: {comp_name} (арт. {article_clean}), цена={price}, кат={category}"
                )

        wb.close()
        return ready_items, new_components, errors + warnings

    except Exception as e:
        logger.error(f"Ошибка импорта: {e}")
        return [], [], [f"Ошибка чтения файла: {e}"]


def parse_assembly_metadata(file_path: str) -> Tuple[str, str, str]:
    """Извлекает только метаданные сборки (код, название, описание)."""
    try:
        wb = load_workbook(file_path, read_only=True, data_only=True)
        ws = wb.active

        title_cell = ws["A1"].value or ""
        title_parts = str(title_cell).replace("СБОРКА:", "").strip().split(" - ", 1)
        code = title_parts[0].strip() if len(title_parts) > 0 else ""
        name = title_parts[1].strip() if len(title_parts) > 1 else ""

        description = ""
        if ws["A2"].value and "Описание:" in str(ws["A2"].value):
            description = str(ws["A2"].value).replace("Описание:", "").strip()

        wb.close()
        return code, name, description
    except Exception:
        return "", "", ""
