from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QTableView, QHeaderView
from PyQt6.QtCore import Qt
from services.component_service import ComponentService
from ui.models.component_table_model import ComponentTableModel
from ui.dialogs.component_dialog import ComponentDialog  # ← новый импорт
from models.component import Component


class ComponentsView(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.service = ComponentService(db_manager)

        layout = QVBoxLayout()
        self.table = QTableView()
        layout.addWidget(self.table)

        btn_add = QPushButton("Добавить")
        btn_edit = QPushButton("Редактировать")
        btn_delete = QPushButton("Удалить")
        btn_import = QPushButton("Импорт из Excel")

        # Подключаем обработчик
        btn_add.clicked.connect(self.on_add_clicked)

        layout.addWidget(btn_add)
        layout.addWidget(btn_edit)
        layout.addWidget(btn_delete)
        layout.addWidget(btn_import)

        self.setLayout(layout)

        # --- Загружаем данные и подключаем модель ---
        self.load_data()

    def load_data(self):
        """Загружает компоненты из БД и обновляет таблицу."""
        components = self.service.get_all_components()
        model = ComponentTableModel(components)
        self.table.setModel(model)

        # Автоматически растягиваем столбцы
        # self.table.resizeColumnsToContents()

        # Настройка фиксированной ширины
        # Порядок колонок: Наименование, Производитель, Категория, Артикул, Ед. изм, Цена
        fixed_widths = [280, 140, 110, 160, 80, 100]

        header = self.table.horizontalHeader()
        for col_index, width in enumerate(fixed_widths):
            header.resizeSection(col_index, width)
            header.setSectionResizeMode(col_index, QHeaderView.ResizeMode.Fixed)

        header.setSectionsMovable(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table.verticalHeader().setVisible(False)

    def on_add_clicked(self):
        """Открывает диалог добавления компонента."""
        # 1. Загружаем список производителей из БД
        manufacturers = self.service.get_all_manufacturers()
        
        # 2. Создаём диалог и передаём список
        dialog = ComponentDialog(self)
        dialog.set_manufacturers(manufacturers)
        
        # 3. Подключаем сигнал и открываем
        dialog.component_accepted.connect(self.on_component_accepted)
        dialog.exec()  # модальный режим

    def on_component_accepted(self, component: Component):
        """Вызывается при успешном добавлении компонента."""
        comp_id = self.service.add_component(component)
        if comp_id:
            # Обновляем таблицу
            self.load_data()
        # Если не удалось (например, дубль артикула) — service уже напечатал ошибку
        # В будущем можно показать QMessageBox
