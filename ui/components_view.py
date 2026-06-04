# ui/components_view.py

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QTableView,
    QHeaderView,
    QMessageBox,
    QAbstractItemView,
    QLineEdit,
    QComboBox,
    QLabel,
    QTextEdit,
)
from PyQt6.QtCore import Qt
from services.component_service import ComponentService
from ui.models.component_table_model import (
    ComponentTableModel,
    ComponentFilterProxyModel,
)
from ui.dialogs.component_dialog import ComponentDialog
from models.component import Component
import logging

logger = logging.getLogger("ElectroSmeta.UI.ComponentsView")


class ComponentsView(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.service = ComponentService(db_manager)
        self.status_manager = None
        self.proxy_model = None  # Будет создан в load_data

        layout = QVBoxLayout()

        # === Панель фильтров ===
        filter_layout = QHBoxLayout()

        # Поиск по наименованию
        filter_layout.addWidget(QLabel("🔍"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по наименованию...")
        self.search_input.textChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.search_input)

        # Фильтр по категории
        filter_layout.addWidget(QLabel("Категория:"))
        self.category_filter = QComboBox()
        self.category_filter.addItem("Все")
        self.category_filter.currentTextChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.category_filter)

        # Фильтр по производителю
        filter_layout.addWidget(QLabel("Производитель:"))
        self.manufacturer_filter = QComboBox()
        self.manufacturer_filter.addItem("Все")
        self.manufacturer_filter.currentTextChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.manufacturer_filter)

        # Кнопка сброса
        btn_reset = QPushButton("Сбросить")
        btn_reset.clicked.connect(self._reset_filters)
        filter_layout.addWidget(btn_reset)

        layout.addLayout(filter_layout)

        # === Таблица ===
        self.table = QTableView()
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        layout.addWidget(self.table)

        # === Поле описания ===
        self.description_label = QLabel("Описание:")
        self.description_label.setStyleSheet("font-weight: bold; margin-top: 10px;")
        layout.addWidget(self.description_label)
        
        self.description_text = QTextEdit()
        self.description_text.setReadOnly(True)
        self.description_text.setMaximumHeight(80)
        self.description_text.setPlaceholderText("Выберите компонент для просмотра описания")
        layout.addWidget(self.description_text)

        # === Кнопки ===
        btn_layout = QHBoxLayout()
        btn_add = QPushButton("Добавить")
        btn_edit = QPushButton("Редактировать")
        btn_delete = QPushButton("Удалить")
        btn_import = QPushButton("Импорт из Excel")

        btn_add.clicked.connect(self.on_add_clicked)
        btn_edit.clicked.connect(self.on_edit_selected)
        btn_delete.clicked.connect(self.on_delete_clicked)
        btn_import.clicked.connect(self.on_import_clicked)

        self.table.doubleClicked.connect(self.on_edit_clicked)
        
        btn_layout.addWidget(btn_add)
        btn_layout.addWidget(btn_edit)
        btn_layout.addWidget(btn_delete)
        btn_layout.addWidget(btn_import)
        layout.addLayout(btn_layout)

        self.setLayout(layout)
        self.load_data()

        # Подписка на сигнал обновления каталога
        main_win = self.window()
        if hasattr(main_win, "components_changed"):
            main_win.components_changed.connect(self.load_data)
            logger.info("✅ Подписан на сигнал components_changed")
        else:
            logger.warning("⚠️ Сигнал components_changed не найден в MainWindow")

    def set_status_manager(self, status_manager):
        """Получает ссылку на менеджер статус-бара."""
        self.status_manager = status_manager

    def _apply_filters(self):
        """Применяет все фильтры к proxy-модели."""
        if self.proxy_model is None:
            return

        category = self.category_filter.currentText()
        manufacturer = self.manufacturer_filter.currentText()
        text = self.search_input.text()

        self.proxy_model.set_category_filter(category)
        self.proxy_model.set_manufacturer_filter(manufacturer)
        self.proxy_model.set_text_filter(text)

    def _reset_filters(self):
        """Сбрасывает все фильтры."""
        self.search_input.clear()
        self.category_filter.setCurrentText("Все")
        self.manufacturer_filter.setCurrentText("Все")

    def _get_component_from_index(self, proxy_index):
        """Получает компонент по индексу proxy-модели."""
        if not proxy_index.isValid():
            return None
        source_index = self.proxy_model.mapToSource(proxy_index)
        return self.components[source_index.row()]

    def _on_selection_changed(self, selected, deselected):
        """Обновляет поле описания при выборе строки."""
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            self.description_text.clear()
            self.description_text.setPlainText("Описание отсутствует")
            return
        
        comp = self._get_component_from_index(indexes[0])
        if comp and hasattr(comp, 'description') and comp.description:
            self.description_text.setPlainText(comp.description)
        else:
            self.description_text.setPlainText("Описание отсутствует")

        # Принудительно обновляем визуальное выделение
        self.table.viewport().update()    

    def load_data(self):
        """Загружает компоненты из БД и обновляет таблицу."""
        logger.info("🔄 Обновление таблицы компонентов...")
        self.components = self.service.get_all_components()

        # Создаём source-модель
        source_model = ComponentTableModel(self.components)

        # Создаём или обновляем proxy-модель
        if self.proxy_model is None:
            self.proxy_model = ComponentFilterProxyModel(self)

        self.proxy_model.setSourceModel(source_model)
        self.table.setModel(self.proxy_model)

        # Заполняем фильтры (сохраняем текущий выбор)
        current_category = self.category_filter.currentText()
        current_manufacturer = self.manufacturer_filter.currentText()

        self.category_filter.blockSignals(True)  # Блокируем сигналы при обновлении
        self.manufacturer_filter.blockSignals(True)

        self.category_filter.clear()
        self.category_filter.addItem("Все")
        categories = sorted(set(c.category for c in self.components if c.category))
        self.category_filter.addItems(categories)

        self.manufacturer_filter.clear()
        self.manufacturer_filter.addItem("Все")
        manufacturers = sorted(
            set(c.manufacturer for c in self.components if c.manufacturer)
        )
        self.manufacturer_filter.addItems(manufacturers)

        # Восстанавливаем выбор
        if current_category in [
            self.category_filter.itemText(i)
            for i in range(self.category_filter.count())
        ]:
            self.category_filter.setCurrentText(current_category)
        if current_manufacturer in [
            self.manufacturer_filter.itemText(i)
            for i in range(self.manufacturer_filter.count())
        ]:
            self.manufacturer_filter.setCurrentText(current_manufacturer)

        self.category_filter.blockSignals(False)
        self.manufacturer_filter.blockSignals(False)

        # Настройка колонок
        fixed_widths = [280, 140, 110, 160, 80, 100]
        header = self.table.horizontalHeader()
        for col_index, width in enumerate(fixed_widths):
            header.resizeSection(col_index, width)
            header.setSectionResizeMode(col_index, QHeaderView.ResizeMode.Interactive) # менять ширину столбцов, вместо Fixed

        header.setSectionsMovable(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table.verticalHeader().setVisible(False)

        # Применяем текущие фильтры
        self._apply_filters()

        # Блокируем сигналы, чтобы не срабатывал _on_selection_changed
        self.table.selectionModel().blockSignals(True)
        
        # Снимаем выделение
        self.table.clearSelection()
        
        # Принудительно обновляем viewport (визуальную часть таблицы)
        self.table.viewport().update()
        
        # Разблокируем сигналы
        self.table.selectionModel().blockSignals(False)

        # подключаем сигнал выбора строки 
        try:
            self.table.selectionModel().selectionChanged.disconnect()
        except (TypeError, RuntimeError):
            pass  # Если ещё не было подключено
        
        self.table.selectionModel().selectionChanged.connect(self._on_selection_changed)
        # Обновляем описание для текущей выбранной строки (если есть)
        self._on_selection_changed(None, None)

    def on_add_clicked(self):
        """Открывает диалог добавления компонента."""
        # 1. Загружаем список производителей из БД
        manufacturers = self.service.get_all_manufacturers()
        categories = self.service.get_all_categories()  # ← Загружаем категории

        # 2. Создаём диалог и передаём список
        dialog = ComponentDialog(self)
        dialog.set_manufacturers(manufacturers)
        dialog.set_categories(categories)  # ← Передаём в диалог

        # 3. Подключаем сигнал и открываем
        dialog.component_accepted.connect(self.on_component_accepted)
        dialog.exec()  # модальный режим

    def on_edit_clicked(self, index):
        """Редактирование по двойному клику"""
        if not index.isValid():
            return
        comp = self._get_component_from_index(index)
        if comp is None:
            return
        self._open_edit_dialog(comp)

    def on_edit_selected(self):
        """Редактирование по кнопке"""
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            QMessageBox.information(
                self, "Информация", "Выберите компонент для редактирования."
            )
            return
        comp = self._get_component_from_index(indexes[0])
        self._open_edit_dialog(comp)

    def _open_edit_dialog(self, comp: Component):
        manufacturers = self.service.get_all_manufacturers()
        categories = self.service.get_all_categories()  # ← Загружаем категории
        dialog = ComponentDialog(self)
        dialog.set_manufacturers(manufacturers)
        dialog.set_categories(categories)  # ← Передаём в диалог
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
            if self.status_manager:
                self.status_manager.show_success(f"Компонент «{comp.name}» {action}")
        else:
            QMessageBox.warning(
                self,
                "Ошибка",
                "Не удалось сохранить.\nПроверьте уникальность артикула.",
            )
            if self.status_manager:
                self.status_manager.show_error("Не удалось сохранить компонент")

    def on_delete_clicked(self):
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            QMessageBox.information(
                self, "Информация", "Выберите компонент для удаления."
            )
            return

        comp = self._get_component_from_index(indexes[0])
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Удалить '{comp.name}'?\nСвязи в сборках удалятся автоматически.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            if self.service.delete_component(comp.id):
                self.load_data()
                if self.status_manager:
                    self.status_manager.show_success(f"Компонент «{comp.name}» удалён")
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

        if self.status_manager:
            self.status_manager.show_success(f"Импорт завершён: {added} компонентов")
        self.load_data()
