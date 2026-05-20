from PyQt6.QtCore import QAbstractTableModel, Qt
from models.component import Component


class ComponentTableModel(QAbstractTableModel):
    def __init__(self, components=None):
        super().__init__()
        self.components = components or [] # компоненты
        self.headers = ["Наименование", "Производитель", "Категория", "Артикул", "Ед. изм", "Цена, руб."] # заголовки

    def rowCount(self, parent=None): # задаем количество строк
        return len(self.components)

    def columnCount(self, parent=None): # задаем количество колонок по количеству заголовков
        return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole): # заполнение ячеек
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

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole): # заполнение заголовков
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
        ):
            return self.headers[section]
        return None
