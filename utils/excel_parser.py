# utils/excel_parser.py

import openpyxl
import xlrd
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import logging

logger = logging.getLogger("ElectroSmeta.Utils.ExcelParser")


class ExcelParser:
    """Парсер Excel-файлов для извлечения данных о компонентах."""

    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.workbook = None
        self.sheet = None
        self.raw_data: List[List[str]] = []

    def load(self) -> bool:
        """Загружает Excel-файл."""
        try:
            suffix = self.file_path.suffix.lower()

            if suffix == ".xlsx":
                # Для новых файлов используем openpyxl
                self.workbook = openpyxl.load_workbook(self.file_path, data_only=True)
                self.sheet = self.workbook.active
                self._extract_raw_data()

            elif suffix == ".xls":
                # Для старых .xls используем xlrd (сохраняет пустые ячейки)
                book = xlrd.open_workbook(self.file_path)
                sheet = book.sheet_by_index(0)

                self.raw_data = []
                for row_idx in range(sheet.nrows):
                    row = []
                    for col_idx in range(sheet.ncols):
                        cell = sheet.cell(row_idx, col_idx)
                        val = cell.value

                        # xlrd возвращает числа как float (например, 7.0 вместо 7)
                        if val is None:
                            row.append("")
                        elif isinstance(val, float) and val == int(val):
                            row.append(str(int(val)))
                        else:
                            row.append(str(val))
                    self.raw_data.append(row)
            else:
                logger.error(f"Неподдерживаемый формат: {suffix}")
                return False

            logger.info(
                f"✅ Файл загружен: {self.file_path.name} ({len(self.raw_data)} строк)"
            )
            return True

        except ImportError:
            logger.error(
                "❌ Не установлена библиотека xlrd. Выполните: pip install xlrd"
            )
            return False
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки файла: {e}", exc_info=True)
            return False

    def _extract_raw_data(self):
        """Извлекает все данные из листа в двумерный массив."""
        self.raw_data = []
        for row in self.sheet.iter_rows(values_only=True):
            self.raw_data.append(
                [str(cell) if cell is not None else "" for cell in row]
            )

    def get_row_count(self) -> int:
        """Возвращает количество строк."""
        return len(self.raw_data)

    def get_col_count(self) -> int:
        """Возвращает максимальное количество колонок."""
        return max(len(row) for row in self.raw_data) if self.raw_data else 0

    def get_row(self, row_idx: int) -> List[str]:
        """Возвращает строку по индексу (0-based)."""
        if 0 <= row_idx < len(self.raw_data):
            return self.raw_data[row_idx]
        return []

    def extract_components(
        self,
        header_row: int,
        col_mapping: Dict[str, int],
        data_start_row: int,
        data_end_row: Optional[int] = None,
    ) -> List[Dict[str, str]]:
        """
        Извлекает компоненты по заданному маппингу.

        Args:
            header_row: индекс строки заголовков (0-based)
            col_mapping: словарь {поле: индекс_колонки}
                Поля: 'name', 'article', 'manufacturer', 'price', 'unit'
            data_start_row: индекс первой строки данных (0-based)
            data_end_row: индекс последней строки данных (опционально)

        Returns:
            Список словарей с данными компонентов
        """
        if data_end_row is None:
            data_end_row = len(self.raw_data)

        components = []

        for row_idx in range(data_start_row, min(data_end_row, len(self.raw_data))):
            row = self.raw_data[row_idx]

            # Пропускаем пустые строки
            if not any(row):
                continue

            # Пропускаем строки с "Итого", "Всего" и т.п.
            row_text = " ".join(row).lower()
            if any(keyword in row_text for keyword in ["итого", "всего", "на сумму"]):
                continue

            component = {}

            # Извлекаем данные по маппингу
            for field, col_idx in col_mapping.items():
                if col_idx is not None and col_idx < len(row):
                    component[field] = row[col_idx].strip()
                else:
                    component[field] = ""

            # Добавляем только если есть хотя бы название или артикул
            if component.get("name") or component.get("article"):
                components.append(component)

        logger.info(f"📊 Извлечено компонентов: {len(components)}")
        return components

    def get_preview_data(self, max_rows: int = 20) -> List[List[str]]:
        """Возвращает первые N строк для предпросмотра."""
        return self.raw_data[:max_rows]
