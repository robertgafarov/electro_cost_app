# utils/pdf_parser.py

import pdfplumber
from pathlib import Path
from typing import List, Dict, Optional
import logging

logger = logging.getLogger("ElectroSmeta.Utils.PDFParser")


class PDFParser:
    """Парсер PDF-файлов для извлечения табличных данных."""

    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.raw_data: List[List[str]] = []
        self.pages_count = 0

    def load(self) -> bool:
        """Загружает PDF-файл и извлекает таблицы."""
        try:
            with pdfplumber.open(self.file_path) as pdf:
                self.pages_count = len(pdf.pages)
                logger.info(
                    f" PDF загружен: {self.file_path.name} ({self.pages_count} стр.)"
                )

                # Извлекаем таблицы со всех страниц
                all_tables = []
                for page_num, page in enumerate(pdf.pages):
                    tables = page.extract_tables()
                    if tables:
                        logger.info(
                            f"  Страница {page_num + 1}: найдено {len(tables)} таблиц"
                        )
                        all_tables.extend(tables)

                if not all_tables:
                    logger.warning("⚠️ Таблицы не найдены в PDF")
                    return False

                # Берём самую большую таблицу (обычно это основная)
                largest_table = max(all_tables, key=len)

                # Конвертируем в наш формат
                self.raw_data = []
                for row in largest_table:
                    # Заменяем None на пустые строки
                    cleaned_row = [
                        str(cell).strip() if cell is not None else "" for cell in row
                    ]
                    self.raw_data.append(cleaned_row)

                logger.info(
                    f"✅ Извлечено {len(self.raw_data)} строк из основной таблицы"
                )
                return True

        except Exception as e:
            logger.error(f"❌ Ошибка загрузки PDF: {e}", exc_info=True)
            return False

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
        Работает идентично ExcelParser для единообразия.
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
