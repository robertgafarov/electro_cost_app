# ui/models/component_table_model.py

from PyQt6.QtCore import QAbstractTableModel, Qt, QSortFilterProxyModel
from models.component import Component


class ComponentTableModel(QAbstractTableModel):
    def __init__(self, components=None):
        super().__init__()
        self.components = components or []  # компоненты
        self.headers = [
            "Наименование",
            "Производитель",
            "Категория",
            "Артикул",
            "Ед. изм",
            "Цена, руб.",
        ]  # заголовки

    def rowCount(self, parent=None):  # задаем количество строк
        return len(self.components)

    def columnCount(
        self, parent=None
    ):  # задаем количество колонок по количеству заголовков
        return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):  # заполнение ячеек
        if role == Qt.ItemDataRole.DisplayRole:
            comp = self.components[index.row()]
            return [
                comp.name,
                comp.manufacturer or "",
                comp.category or "",
                comp.article,
                comp.unit,
                f"{comp.price:.2f}",
            ][index.column()]
        return None

    def headerData(
        self, section, orientation, role=Qt.ItemDataRole.DisplayRole
    ):  # заполнение заголовков
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
        ):
            return self.headers[section]
        return None


# фильтр
class ComponentFilterProxyModel(QSortFilterProxyModel):
    """Proxy-модель для фильтрации компонентов."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.filter_category = ""
        self.filter_manufacturer = ""
        self.filter_text = ""

    def set_category_filter(self, category: str):
        """Устанавливает фильтр по категории."""
        self.filter_category = category
        self.invalidateFilter()

    def set_manufacturer_filter(self, manufacturer: str):
        """Устанавливает фильтр по производителю."""
        self.filter_manufacturer = manufacturer
        self.invalidateFilter()

    def set_text_filter(self, text: str):
        """Устанавливает текстовый фильтр (поиск по наименованию)."""
        self.filter_text = text.lower()
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row, source_parent):
        """Проверяет, должна ли строка отображаться."""
        model = self.sourceModel()

        # Индексы колонок (должны совпадать с ComponentTableModel)
        NAME_COL = 0
        MANUFACTURER_COL = 1
        CATEGORY_COL = 2

        # Получаем значения ячеек
        name_idx = model.index(source_row, NAME_COL, source_parent)
        manufacturer_idx = model.index(source_row, MANUFACTURER_COL, source_parent)
        category_idx = model.index(source_row, CATEGORY_COL, source_parent)

        name = model.data(name_idx) or ""
        manufacturer = model.data(manufacturer_idx) or ""
        category = model.data(category_idx) or ""

        # Проверяем фильтры
        if self.filter_category and self.filter_category != "Все":
            if category != self.filter_category:
                return False

        if self.filter_manufacturer and self.filter_manufacturer != "Все":
            if manufacturer != self.filter_manufacturer:
                return False

        if self.filter_text:
            if self.filter_text not in name.lower():
                return False

        return True
