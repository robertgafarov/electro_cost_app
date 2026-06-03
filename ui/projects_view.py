# ui/projects_view.py

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QTableView,
    QHeaderView,
    QMessageBox,
    QAbstractItemView,
    QInputDialog,
)
from PyQt6.QtCore import Qt
import logging

from services.project_service import ProjectService
from models.project import Project

logger = logging.getLogger("ElectroSmeta.UI.ProjectsView")


class ProjectsView(QWidget):
    """Вкладка управления проектами."""

    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.service = ProjectService(db_manager)
        self.status_manager = None  # Будет установлен из MainWindow
        self.assemblies_view = None  # Для доступа к сборкам при добавлении в проект

        layout = QVBoxLayout()

        # Таблица проектов
        self.table = QTableView()
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        layout.addWidget(self.table)

        # Кнопки
        btn_add = QPushButton("Создать проект")
        btn_edit = QPushButton("Редактировать")
        btn_delete = QPushButton("Удалить")
        btn_export = QPushButton("📤 Экспорт сметы в Excel")

        btn_add.clicked.connect(self.on_add_clicked)
        btn_edit.clicked.connect(self.on_edit_clicked)
        btn_delete.clicked.connect(self.on_delete_clicked)
        btn_export.clicked.connect(self.on_export_clicked)

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(btn_add)
        btn_layout.addWidget(btn_edit)
        btn_layout.addWidget(btn_delete)
        btn_layout.addWidget(btn_export) 
        

        layout.addLayout(btn_layout) 

        self.setLayout(layout)
        self.load_data()

    def set_status_manager(self, status_manager):
        """Получает ссылку на менеджер статус-бара."""
        self.status_manager = status_manager

    def set_assemblies_view(self, assemblies_view):
        """Сохраняет ссылку на AssembliesView для доступа к данным сборок."""
        self.assemblies_view = assemblies_view

    def load_data(self):
        """Загружает и отображает все проекты."""
        from ui.models.project_table_model import ProjectTableModel

        logger.info("🔄 Обновление таблицы проектов...")
        self.projects = self.service.get_all_projects()
        model = ProjectTableModel(self.projects)
        self.table.setModel(model)

        # Ширина колонок: Название, Позиций, Стоимость, Описание, Обновлён
        fixed_widths = [250, 80, 120, 300, 150]
        header = self.table.horizontalHeader()
        for col_index, width in enumerate(fixed_widths):
            header.resizeSection(col_index, width)
            header.setSectionResizeMode(col_index, QHeaderView.ResizeMode.Fixed)

        header.setSectionsMovable(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table.verticalHeader().setVisible(False)

    def on_add_clicked(self):
        """Создание нового проекта через простой диалог."""
        name, ok = QInputDialog.getText(self, "Новый проект", "Название проекта:")
        if ok and name.strip():
            desc, _ = QInputDialog.getText(
                self, "Новый проект", "Описание (необязательно):"
            )
            project = Project(name=name.strip(), description=desc.strip() or None)
            new_id = self.service.add_project(project)
            if new_id:
                self.load_data()
                if self.status_manager:
                    self.status_manager.show_success(f"Проект «{name}» создан")
                # Сразу открываем редактирование для добавления позиций
                project.id = new_id
                self._open_edit_dialog(project)
            else:
                QMessageBox.warning(self, "Ошибка", "Не удалось создать проект.")
                if self.status_manager:
                    self.status_manager.show_error("Не удалось создать проект")

    def on_edit_clicked(self):
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            QMessageBox.information(
                self, "Информация", "Выберите проект для редактирования."
            )
            return
        proj = self.projects[indexes[0].row()]
        self._open_edit_dialog(proj)

    def _open_edit_dialog(self, project: Project):
        """Открывает диалог редактирования проекта."""
        from ui.dialogs.project_dialog import ProjectDialog

        dialog = ProjectDialog(self, project, self.db_manager)
        dialog.project_accepted.connect(self.on_project_saved)
        dialog.exec()

    def on_project_saved(self, project: Project):
        """Сохраняет проект и его состав."""
        if project.id:
            self.service.update_project(project)
            success = self.service.save_project_items(project.id, project.items)
        else:
            new_id = self.service.add_project(project)
            if new_id:
                project.id = new_id
                success = self.service.save_project_items(new_id, project.items)
            else:
                success = False

        if success:
            self.load_data()
            if self.status_manager:
                self.status_manager.show_success(f"Проект «{project.name}» сохранён")
        else:
            QMessageBox.warning(self, "Ошибка", "Не удалось сохранить проект.")
            if self.status_manager:
                self.status_manager.show_error("Не удалось сохранить проект")

    def on_delete_clicked(self):
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            QMessageBox.information(self, "Информация", "Выберите проект для удаления.")
            return

        proj = self.projects[indexes[0].row()]
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            f"Удалить проект '{proj.name}'?\nВсе позиции будут удалены.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            if self.service.delete_project(proj.id):
                self.load_data()
                if self.status_manager:
                    self.status_manager.show_success(f"Проект «{proj.name}» удалён")

    def on_export_clicked(self):
        """Экспорт сметы проекта в Excel."""
        from PyQt6.QtWidgets import QFileDialog
        from utils.project_exporter import export_project_to_excel
        from datetime import datetime

        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            QMessageBox.information(self, "Информация", "Выберите проект для экспорта.")
            return

        proj = self.projects[indexes[0].row()]

        default_name = f"Смета_{proj.name}_{datetime.now().strftime('%Y%m%d')}.xlsx"
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Экспорт сметы", default_name, "Excel Files (*.xlsx)"
        )

        if file_path:
            if export_project_to_excel(proj, file_path):
                if self.status_manager:
                    self.status_manager.show_success(
                        f"Экспорт завершён: {proj.name} ({proj.total_cost:,} ₽)".replace(
                            ",", " "
                        )
                    )
            else:
                QMessageBox.warning(
                    self, "Ошибка", "Не удалось экспортировать смету.\nСм. лог."
                )
                if self.status_manager:
                    self.status_manager.show_error("Ошибка экспорта сметы")
