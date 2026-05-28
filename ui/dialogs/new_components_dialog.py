from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QTableView, 
                             QDialogButtonBox, QMessageBox, QAbstractItemView)
from PyQt6.QtCore import Qt, QAbstractTableModel
from typing import List, Dict
import logging

logger = logging.getLogger("ElectroSmeta.UI.NewComponentsDialog")


class NewComponentsModel(QAbstractTableModel):
    def __init__(self, components: List[Dict]):
        super().__init__()
        self.components = components
        self.headers = ["Название", "Артикул", "Категория", "Производитель", "Ед.изм", "Цена", "Кол-во"]
        logger.debug(f"Модель создана: {len(components)} компонентов")

    def rowCount(self, parent=None):
        return len(self.components)

    def columnCount(self, parent=None):
        return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or index.row() >= len(self.components):
            return None
        
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
            try:
                comp = self.components[index.row()]
                col = index.column()
                values = [
                    comp.get('name', ''),
                    comp.get('article', ''),
                    comp.get('category', ''),
                    comp.get('manufacturer', ''),
                    comp.get('unit', 'шт'),
                    str(comp.get('price', 0.0)),
                    str(comp.get('quantity', 1.0))
                ]
                return values[col] if col < len(values) else ""
            except Exception as e:
                logger.error(f"Ошибка в data(): {e}")
                return ""
        
        return None

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if role == Qt.ItemDataRole.EditRole and index.isValid():
            try:
                comp = self.components[index.row()]
                fields = ['name', 'article', 'category', 'manufacturer', 'unit', 'price', 'quantity']
                field = fields[index.column()]
                
                if field in ('price', 'quantity'):
                    try:
                        value = float(value)
                    except (ValueError, TypeError):
                        return False
                
                comp[field] = value
                self.dataChanged.emit(index, index, [role])
                return True
            except Exception as e:
                logger.error(f"Ошибка в setData(): {e}")
                return False
        return False

    def flags(self, index):
        base = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        if index.column() in (2, 3, 4, 5):  # Категория, Производитель, Ед.изм, Цена
            return base | Qt.ItemFlag.ItemIsEditable
        return base

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.headers[section]
        return None


class NewComponentsDialog(QDialog):
    def __init__(self, parent=None, components: List[Dict] = None):
        super().__init__(parent)
        self.components = components or []
        logger.info(f"Создание диалога: {len(self.components)} новых компонентов")
        
        self.setWindowTitle(f"Новые компоненты ({len(self.components)} шт)")
        self.resize(950, 450)
        self.setup_ui()

    def setup_ui(self):
        try:
            layout = QVBoxLayout()
            
            info = QLabel(f"⚠️ Обнаружено {len(self.components)} новых компонентов.\n"
                         f"Заполните обязательные поля: <b>Категория</b> и <b>Цена</b>.")
            info.setWordWrap(True)
            info.setStyleSheet("color: #d35400; padding: 10px; background: #fef5e7; border-radius: 5px;")
            layout.addWidget(info)
            
            self.model = NewComponentsModel(self.components)
            self.table = QTableView()
            self.table.setModel(self.model)
            self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            
            widths = [200, 120, 150, 150, 80, 100, 80]
            for i, w in enumerate(widths):
                self.table.setColumnWidth(i, w)
            
            layout.addWidget(self.table)
            
            btns = QDialogButtonBox(
                QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
            )
            btns.accepted.connect(self.validate_and_accept)
            btns.rejected.connect(self.reject)
            layout.addWidget(btns)
            
            self.setLayout(layout)
            logger.debug("UI создан успешно")
            
        except Exception as e:
            logger.error(f"Ошибка при создании UI: {e}", exc_info=True)
            raise

    def validate_and_accept(self):
        missing = []
        for i, comp in enumerate(self.components):
            if not comp.get('category'):
                missing.append(f"Строка {i+1}: нет категории")
            if not comp.get('price') or comp.get('price') <= 0:
                missing.append(f"Строка {i+1}: нет цены")
        
        if missing:
            QMessageBox.warning(self, "Заполните поля", "\n".join(missing[:5]))
            return
        
        logger.info("Валидация пройдена, принимаем данные")
        self.accept()

    def get_components(self) -> List[Dict]:
        return self.components