from PyQt6.QtCore import QAbstractTableModel, Qt


class AssemblyTableModel(QAbstractTableModel):
    def __init__(self, assemblies=None):
        super().__init__()
        self.assemblies = assemblies or []
        self.headers = ["Код", "Название", "Позиций", "Стоимость", "Описание"]

    def rowCount(self, parent=None):
        return len(self.assemblies)

    def columnCount(self, parent=None):
        return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        # === ВЫРАВНИВАНИЕ ===
        if role == Qt.ItemDataRole.TextAlignmentRole:
            alignment_map = {
                0: Qt.AlignmentFlag.AlignCenter,  # Код — по центру
                1: Qt.AlignmentFlag.AlignLeft
                | Qt.AlignmentFlag.AlignVCenter,  # Название — слева
                2: Qt.AlignmentFlag.AlignCenter,  # Позиций — по центру
                3: Qt.AlignmentFlag.AlignRight
                | Qt.AlignmentFlag.AlignVCenter,  # Стоимость — справа
                4: Qt.AlignmentFlag.AlignLeft
                | Qt.AlignmentFlag.AlignVCenter,  # Описание — слева
            }
            return alignment_map.get(index.column(), Qt.AlignmentFlag.AlignLeft)

        # === ОТОБРАЖЕНИЕ ТЕКСТА ===
        if role == Qt.ItemDataRole.DisplayRole:
            asm = self.assemblies[index.row()]
            return [
                asm.code,
                asm.name,
                str(asm.items_count),
                f"{asm.total_cost:,} ₽".replace(",", " "),
                asm.description or "",
            ][index.column()]

        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
        ):
            return self.headers[section]
        return None
