from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QComboBox,
    QPushButton,
    QTableView,
    QHeaderView,
    QAbstractItemView,
    QDialogButtonBox,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QStandardItemModel, QStandardItem
from services.component_service import ComponentService
from models.component import Component


class ComponentSelectorDialog(QDialog):
    """Диалог выбора компонента с фильтрами по категориям."""

    def __init__(self, parent=None, db_manager=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.service = ComponentService(db_manager)
        self.selected_components = []
        self.all_components = []

        self.setWindowTitle("Выбор компонента")
        self.resize(800, 600)
        self.setup_ui()
        self.load_components()

    def setup_ui(self):
        layout = QVBoxLayout()

        # Фильтры
        filter_layout = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 Поиск по названию или артикулу...")
        self.search_edit.textChanged.connect(self.apply_filters)
        filter_layout.addWidget(QLabel("Поиск:"))
        filter_layout.addWidget(self.search_edit, 2)

        self.category_combo = QComboBox()
        self.category_combo.addItem("Все категории", None)
        self.category_combo.currentIndexChanged.connect(self.apply_filters)
        filter_layout.addWidget(QLabel("Категория:"))
        filter_layout.addWidget(self.category_combo)

        self.manufacturer_combo = QComboBox()
        self.manufacturer_combo.addItem("Все производители", None)
        self.manufacturer_combo.currentIndexChanged.connect(self.apply_filters)
        filter_layout.addWidget(QLabel("Производитель:"))
        filter_layout.addWidget(self.manufacturer_combo)

        layout.addLayout(filter_layout)

        # Таблица
        self.table = QTableView()
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.doubleClicked.connect(self.on_accept)
        layout.addWidget(self.table)

        # Кнопки
        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self.on_accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

        self.setLayout(layout)

    def load_components(self):
        """Загружает все компоненты и заполняет фильтры."""
        self.all_components = self.service.get_all_components()
        categories = sorted(set(c.category for c in self.all_components if c.category))
        for cat in categories:
            self.category_combo.addItem(cat, cat)
        manufacturers = sorted(set(c.manufacturer for c in self.all_components if c.manufacturer))
        for manuf in manufacturers:
            self.manufacturer_combo.addItem(manuf, manuf)
        self.apply_filters()

    def _get_filtered_components(self):
        """Вспомогательный метод: возвращает отфильтрованный список компонентов."""
        search_text = self.search_edit.text().lower()
        category = self.category_combo.currentData()
        manufacturer = self.manufacturer_combo.currentData()
        
        filtered = []
        for comp in self.all_components:
            if search_text and search_text not in comp.name.lower() and search_text not in comp.article.lower():
                continue
            if category and comp.category != category:
                continue
            if manufacturer and comp.manufacturer != manufacturer:
                continue
            filtered.append(comp)
        return filtered

    def apply_filters(self):
        """Применяет фильтры и обновляет таблицу."""
        filtered = self._get_filtered_components()

        model = QStandardItemModel()
        model.setHorizontalHeaderLabels(["Название", "Артикул", "Производитель", "Категория", "Цена", "Ед."])

        for comp in filtered:
            model.appendRow([
                QStandardItem(comp.name),
                QStandardItem(comp.article),
                QStandardItem(comp.manufacturer or ""),
                QStandardItem(comp.category or ""),
                QStandardItem(f"{comp.price:.2f} ₽"),
                QStandardItem(comp.unit),
            ])

        self.table.setModel(model)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)

    def on_accept(self):
        """Собирает выбранные компоненты и закрывает диалог."""
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            return

        # Индексы строк таблицы соответствуют порядку в отфильтрованном списке
        filtered = self._get_filtered_components()
        self.selected_components = [filtered[row.row()] for row in indexes]
        self.accept()