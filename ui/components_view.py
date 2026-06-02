from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QPushButton,
    QTableView,
    QHeaderView,
    QMessageBox,
    QAbstractItemView,
)
from PyQt6.QtCore import Qt
from services.component_service import ComponentService
from ui.models.component_table_model import ComponentTableModel
from ui.dialogs.component_dialog import ComponentDialog  # ← новый импорт
from models.component import Component
import logging
logger = logging.getLogger("ElectroSmeta.UI.ComponentsView")

class ComponentsView(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.service = ComponentService(db_manager)
        self.status_manager = None  # Будет установлен из MainWindow

        layout = QVBoxLayout()
        self.table = QTableView()
        # === ВЫДЕЛЕНИЕ СТРОК, А НЕ ЯЧЕЕК ===
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        # ===================================
        layout.addWidget(self.table)

        # Создаем кнопки
        btn_add = QPushButton("Добавить")
        btn_edit = QPushButton("Редактировать")
        btn_delete = QPushButton("Удалить")
        btn_import = QPushButton("Импорт из Excel")

        # Подключаем обработчик кнопок
        btn_add.clicked.connect(self.on_add_clicked)
        btn_edit.clicked.connect(self.on_edit_selected)
        btn_delete.clicked.connect(self.on_delete_clicked)
        btn_import.clicked.connect(self.on_import_clicked)

        self.table.doubleClicked.connect(self.on_edit_clicked)  # ← двойной клик

        layout.addWidget(btn_add)
        layout.addWidget(btn_edit)
        layout.addWidget(btn_delete)
        layout.addWidget(btn_import)

        self.setLayout(layout)

        # --- Загружаем данные и подключаем модель ---
        self.load_data()
        
        #  Подписываемся на сигнал обновления каталога
        main_win = self.window()
        if hasattr(main_win, 'components_changed'):
            main_win.components_changed.connect(self.load_data)
            logger.info("✅ Подписан на сигнал components_changed")
        else:
            logger.warning("⚠️ Сигнал components_changed не найден в MainWindow")

    def set_status_manager(self, status_manager):
        """Получает ссылку на менеджер статус-бара."""
        self.status_manager = status_manager

    def load_data(self):
        """Загружает компоненты из БД и обновляет таблицу."""
        logger.info("🔄 Обновление таблицы компонентов...")
        # components = self.service.get_all_components()
        self.components = (
            self.service.get_all_components()
        )  # кэшируем для быстрого доступа
        model = ComponentTableModel(self.components)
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
        categories = self.service.get_all_categories()  # ← Загружаем категории

        # 2. Создаём диалог и передаём список
        dialog = ComponentDialog(self)
        dialog.set_manufacturers(manufacturers)
        dialog.set_categories(categories)         # ← Передаём в диалог

        # 3. Подключаем сигнал и открываем
        dialog.component_accepted.connect(self.on_component_accepted)
        dialog.exec()  # модальный режим

    def on_edit_clicked(self, index):
        """Редактирование по двойному клику"""
        if not index.isValid():
            return
        comp = self.components[index.row()]
        self._open_edit_dialog(comp)

    def on_edit_selected(self):
        """Редактирование по кнопке"""
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            QMessageBox.information(
                self, "Информация", "Выберите компонент для редактирования."
            )
            return
        comp = self.components[indexes[0].row()]
        self._open_edit_dialog(comp)

    def _open_edit_dialog(self, comp: Component):
        manufacturers = self.service.get_all_manufacturers()
        categories = self.service.get_all_categories()  # ← Загружаем категории
        dialog = ComponentDialog(self)
        dialog.set_manufacturers(manufacturers)
        dialog.set_categories(categories)         # ← Передаём в диалог
        dialog.set_edit_data(comp)
        dialog.component_accepted.connect(self.on_component_accepted)
        dialog.exec()

    def on_component_accepted(self, comp: Component):
        """Маршрутизация: добавление или обновление"""
        print(f"🔄 View получил компонент: ID={comp.id}")

        if comp.id is not None:
            # Режим редактирования
            success = self.service.update_component(comp)
            action = "обновлён"
        else:
            # Режим добавления
            new_id = self.service.add_component(comp)
            success = new_id is not None
            action = "добавлен"

        if success:
            print(f"✅ Компонент успешно {action}")
            self.load_data()
        else:
            QMessageBox.warning(
                self,
                "Ошибка",
                "Не удалось сохранить.\nПроверьте уникальность артикула.",
            )

    def on_delete_clicked(self):
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            QMessageBox.information(
                self, "Информация", "Выберите компонент для удаления."
            )
            return

        comp = self.components[indexes[0].row()]
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Удалить '{comp.name}'?\nСвязи в сборках удалятся автоматически.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            if self.service.delete_component(comp.id):
                self.load_data()
            else:
                QMessageBox.warning(self, "Ошибка", "Не удалось удалить компонент.")

    def on_import_clicked(self):
        from PyQt6.QtWidgets import QFileDialog
        from utils.excel_importer import import_components_from_excel
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Импорт из Excel", "", "Excel Files (*.xlsx *.xls)"
        )
        if not file_path:
            return
        
        components, errors = import_components_from_excel(file_path)
        
        # Сохраняем в БД
        added = 0
        for comp in components:
            if self.service.add_component(comp):
                added += 1
        
        # Показываем результат
        message = f"✅ Добавлено: {added}\n"
        if errors:
            message += f"⚠️ Пропущено: {len(errors)}\n\n" + "\n".join(errors[:5])
            if len(errors) > 5:
                message += f"\n... и ещё {len(errors) - 5}"
        
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.information(self, "Результат импорта", message)
        self.load_data()
        
    # def on_component_accepted(self, component: Component):
    #     """Вызывается при успешном добавлении компонента."""
    #     comp_id = self.service.add_component(component)
    #     if comp_id:
    #         # Обновляем таблицу
    #         self.load_data()
    #     # Если не удалось (например, дубль артикула) — service уже напечатал ошибку
    #     # В будущем можно показать QMessageBox
