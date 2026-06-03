# ui/assemblies_view.py

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QTableView,
    QHeaderView,
    QMessageBox,
    QAbstractItemView,
    QFileDialog,
)
from PyQt6.QtCore import Qt
from datetime import datetime
import logging

from services.assembly_service import AssemblyService
from services.component_service import ComponentService
from models.assembly import Assembly, AssemblyItem
from models.component import Component

logger = logging.getLogger("ElectroSmeta.UI.AssembliesView")


class AssembliesView(QWidget):
    """Вкладка управления сборками."""

    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.service = AssemblyService(db_manager)
        self.status_manager = None  # Будет установлен из MainWindow
        self.components_view = None  # Ссылка для обновления каталога компонентов

        layout = QVBoxLayout()

        # Таблица сборок
        self.table = QTableView()
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        layout.addWidget(self.table)

        # Кнопки
        btn_add = QPushButton("Создать сборку")
        btn_edit = QPushButton("Редактировать")
        btn_delete = QPushButton("Удалить")
        btn_duplicate = QPushButton("Дублировать")
        btn_export = QPushButton("📤 Экспорт в Excel")
        btn_import = QPushButton("📥 Импорт из Excel")

        btn_add.clicked.connect(self.on_add_clicked)
        btn_edit.clicked.connect(self.on_edit_clicked)
        btn_delete.clicked.connect(self.on_delete_clicked)
        btn_duplicate.clicked.connect(self.on_duplicate_clicked)
        btn_export.clicked.connect(self.on_export_clicked)
        btn_import.clicked.connect(self.on_import_clicked)

        # Ряд 1: CRUD-операции
        crud_layout = QHBoxLayout()
        crud_layout.addWidget(btn_add)
        crud_layout.addWidget(btn_edit)
        crud_layout.addWidget(btn_delete)
        crud_layout.addWidget(btn_duplicate)
        layout.addLayout(crud_layout)

        # Ряд 2: Импорт/Экспорт
        io_layout = QHBoxLayout()
        io_layout.addWidget(btn_export)
        io_layout.addWidget(btn_import)
        # io_layout.addStretch() # притягивает кнопки к краю
        layout.addLayout(io_layout)

        self.setLayout(layout)
        self.load_data()

    def set_status_manager(self, status_manager):
        """Получает ссылку на менеджер статус-бара."""
        self.status_manager = status_manager

    def set_components_view(self, components_view):
        """Сохраняет ссылку на ComponentsView для прямого обновления."""
        self.components_view = components_view

    def load_data(self):
        """Загружает и отображает все сборки."""
        from ui.models.assembly_table_model import AssemblyTableModel

        self.assemblies = self.service.get_all_assemblies()
        model = AssemblyTableModel(self.assemblies)
        self.table.setModel(model)

        # Фиксированная ширина колонок: Код, Название, Позиций, Стоимость, Описание
        fixed_widths = [80, 250, 80, 100, 400]
        header = self.table.horizontalHeader()
        for col_index, width in enumerate(fixed_widths):
            header.resizeSection(col_index, width)
            header.setSectionResizeMode(col_index, QHeaderView.ResizeMode.Fixed)

        header.setSectionsMovable(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table.verticalHeader().setVisible(False)

    # === CRUD операции ===

    def on_add_clicked(self):
        from ui.dialogs.assembly_dialog import AssemblyDialog

        dialog = AssemblyDialog(self, Assembly(code="", name=""))
        dialog.assembly_accepted.connect(self.on_assembly_saved)
        dialog.exec()

    def on_edit_clicked(self):
        from ui.dialogs.assembly_dialog import AssemblyDialog

        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            return
        asm = self.assemblies[indexes[0].row()]
        dialog = AssemblyDialog(self, asm)
        dialog.assembly_accepted.connect(self.on_assembly_saved)
        dialog.exec()

    def on_delete_clicked(self):
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            QMessageBox.information(self, "Информация", "Выберите сборку для удаления.")
            return

        asm = self.assemblies[indexes[0].row()]
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Удалить сборку '{asm.code} - {asm.name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            if self.service.delete_assembly(asm.id):
                self.load_data()
                if self.status_manager:
                    self.status_manager.show_success(f"Сборка «{asm.code}» удалена")

    def on_duplicate_clicked(self):
        from ui.dialogs.assembly_dialog import AssemblyDialog

        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            QMessageBox.information(
                self, "Информация", "Выберите сборку для дублирования."
            )
            return

        src = self.assemblies[indexes[0].row()]
        copy = Assembly(
            id=None,
            code=src.code + "_COPY",
            name=src.name + " (копия)",
            description=src.description,
            items=list(src.items),
        )
        dialog = AssemblyDialog(self, copy)
        dialog.assembly_accepted.connect(self.on_assembly_saved)
        dialog.exec()

    def on_assembly_saved(self, assembly: Assembly):
        """Сохраняет сборку (создание или обновление)."""
        if assembly.id:
            success = self.service.update_assembly(assembly)
            self.service.clear_assembly_items(assembly.id)
            for item in assembly.items:
                self.service.add_assembly_item(
                    assembly.id, item.component_id, item.quantity
                )
        else:
            new_id = self.service.add_assembly(assembly)
            if new_id:
                for item in assembly.items:
                    self.service.add_assembly_item(
                        new_id, item.component_id, item.quantity
                    )
                success = True
            else:
                success = False

        if success:
            self.load_data()
            # Обновляем каталог компонентов, если он доступен
            self._refresh_components_view()
            if self.status_manager:
                action = "обновлена" if assembly.id else "создана"
                self.status_manager.show_success(f"Сборка «{assembly.code}» {action}")
        else:
            QMessageBox.warning(
                self,
                "Ошибка",
                "Не удалось сохранить сборку. Проверьте уникальность кода.",
            )
            if self.status_manager:
                self.status_manager.show_error("Не удалось сохранить сборку")

    # === Экспорт и Импорт ===

    def on_export_clicked(self):
        """Экспорт выбранной сборки в Excel."""
        from utils.assembly_exporter import export_assembly_to_excel

        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            QMessageBox.information(self, "Информация", "Выберите сборку для экспорта.")
            return

        asm = self.assemblies[indexes[0].row()]
        default_name = f"Assembly_{asm.code}_{datetime.now().strftime('%Y%m%d')}.xlsx"
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Экспорт сборки", default_name, "Excel Files (*.xlsx)"
        )

        if file_path:
            if export_assembly_to_excel(asm, file_path):
                if self.status_manager:
                    self.status_manager.show_success(f"Экспорт завершён: {asm.code}")
            else:
                QMessageBox.warning(
                    self, "Ошибка", "Не удалось экспортировать сборку.\nСм. лог."
                )
                if self.status_manager:
                    self.status_manager.show_error("Ошибка экспорта")

    def on_import_clicked(self):
        """Импорт сборки из Excel с обработкой новых компонентов."""
        from utils.assembly_importer import (
            import_assembly_from_excel,
            parse_assembly_metadata,
        )
        from ui.dialogs.assembly_dialog import AssemblyDialog
        from ui.dialogs.new_components_dialog import NewComponentsDialog

        try:
            logger.info("Начало импорта сборки...")

            file_path, _ = QFileDialog.getOpenFileName(
                self, "Импорт сборки", "", "Excel Files (*.xlsx)"
            )
            if not file_path:
                logger.info("Импорт отменён (выбор файла)")
                return

            logger.info(f"Выбран файл: {file_path}")

            # Загружаем каталог
            comp_service = ComponentService(self.db_manager)
            components_db = comp_service.get_all_components()
            logger.info(f"Загружено {len(components_db)} компонентов")

            # Парсим Excel
            ready_items, new_components, errors = import_assembly_from_excel(
                file_path, components_db
            )
            logger.info(
                f"Результат: готовых={len(ready_items)}, "
                f"новых={len(new_components)}, ошибок={len(errors)}"
            )

            if errors and not ready_items and not new_components:
                logger.warning("Критические ошибки парсинга")
                QMessageBox.warning(self, "Ошибка", "\n".join(errors))
                return

            # Обработка новых компонентов
            if new_components:
                logger.info(
                    f"Обнаружено {len(new_components)} новых. Открываю диалог..."
                )
                dialog = NewComponentsDialog(self, new_components)

                if dialog.exec():
                    logger.info("Пользователь подтвердил данные. Сохраняю в БД...")
                    for comp_data in dialog.get_components():
                        try:
                            new_comp = Component(
                                id=None,
                                name=comp_data["name"],
                                manufacturer=comp_data.get("manufacturer") or None,
                                category=comp_data.get("category") or None,
                                article=comp_data["article"],
                                internal_id=None,
                                unit=comp_data.get("unit", "шт"),
                                price=comp_data.get("price", 0.0),
                                description=None,
                            )
                            new_id = comp_service.add_component(new_comp)
                            if new_id:
                                new_comp.id = new_id
                                ready_items.append(
                                    AssemblyItem(
                                        id=None,
                                        assembly_id=0,
                                        component_id=new_id,
                                        quantity=comp_data.get("quantity", 1.0),
                                        component=new_comp,
                                    )
                                )
                                logger.info(
                                    f"✅ Компонент '{new_comp.name}' создан (ID: {new_id})"
                                )
                            else:
                                logger.error(f"❌ Не удалось создать '{new_comp.name}'")
                        except Exception as e:
                            logger.error(
                                f"Ошибка создания компонента: {e}", exc_info=True
                            )
                else:
                    logger.info("Импорт отменён в диалоге новых компонентов")
                    return

            if not ready_items:
                QMessageBox.information(
                    self, "Пусто", "В файле нет компонентов для импорта."
                )
                return

            # Извлекаем метаданные сборки
            code, name, description = parse_assembly_metadata(file_path)

            # Открываем диалог создания сборки
            assembly = Assembly(
                id=None,
                code=code or "NEW",
                name=name or "Новая сборка",
                description=description or None,
                items=ready_items,
            )

            dialog = AssemblyDialog(self, assembly)
            dialog.assembly_accepted.connect(self.on_assembly_saved)
            dialog.exec()

            logger.info("✅ Импорт успешно завершён")

            # Обновляем каталог компонентов после импорта
            self._refresh_components_view()

            if self.status_manager:
                self.status_manager.show_success(
                    f"Импорт завершён: {len(ready_items)} поз., {len(new_components)} новых"
                )

        except Exception as e:
            logger.critical(f"💥 Критическая ошибка импорта: {e}", exc_info=True)
            QMessageBox.critical(
                self,
                "Критическая ошибка",
                f"При импорте произошла ошибка:\n{e}\n\nСм. лог.",
            )

    # === Вспомогательные методы ===

    def _refresh_components_view(self):
        """Обновляет таблицу компонентов, если ссылка установлена."""
        if self.components_view is not None:
            logger.info("🔄 Обновляю вкладку Компоненты напрямую")
            self.components_view.load_data()
