from PyQt6.QtCore import QAbstractTableModel, Qt


class ProjectTableModel(QAbstractTableModel):
    """Модель для таблицы проектов."""

    def __init__(self, projects=None):
        super().__init__()
        self.projects = projects or []
        self.headers = ["Название", "Позиций", "Стоимость", "Описание", "Обновлён"]

    def rowCount(self, parent=None):
        return len(self.projects)

    def columnCount(self, parent=None):
        return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        proj = self.projects[index.row()]

        if role == Qt.ItemDataRole.DisplayRole:
            values = [
                proj.name,
                str(proj.items_count),
                f"{proj.total_cost:,} ₽".replace(",", " "),
                proj.description or "",
                proj.updated_at[:16] if proj.updated_at else "",  # Обрезаем секунды
            ]
            return values[index.column()]

        if role == Qt.ItemDataRole.TextAlignmentRole:
            alignment_map = {
                0: Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                1: Qt.AlignmentFlag.AlignCenter,
                2: Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                3: Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                4: Qt.AlignmentFlag.AlignCenter,
            }
            return alignment_map.get(index.column(), Qt.AlignmentFlag.AlignLeft)

        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
        ):
            return self.headers[section]
        return None
