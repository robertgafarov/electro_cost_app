from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QPushButton,
    QTableView,
    QHeaderView,
    QAbstractItemView,
    QDialogButtonBox,
    QMessageBox,
    QInputDialog,
    QMenu,
    
)
from PyQt6.QtCore import Qt, pyqtSignal, QAbstractTableModel
from PyQt6.QtGui import QAction, QFont, QStandardItemModel, QStandardItem
import math
import logging

from models.project import Project, ProjectItem
from services.assembly_service import AssemblyService
from services.component_service import ComponentService

logger = logging.getLogger("ElectroSmeta.UI.ProjectDialog")


class ProjectItemsModel(QAbstractTableModel):
    """Модель для таблицы состава проекта."""

    def __init__(self, items=None):
        super().__init__()
        self.items = items or []
        self.headers = [
            "Тип",
            "Наименование",
            "Код/Артикул",
            "Ед.",
            "Цена за ед.",
            "Кол-во",
            "Сумма",
        ]

    def rowCount(self, parent=None):
        return len(self.items)

    def columnCount(self, parent=None):
        return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        item = self.items[index.row()]

        if role == Qt.ItemDataRole.DisplayRole:
            if item.is_assembly:
                type_str = "📦 Сборка"
                name = item.assembly_name or "?"
                code = item.assembly_code or "?"
                unit = "шт"
            else:
                type_str = "🔩 Компонент"
                name = item.component_name or "?"
                code = item.component_article or "?"
                unit = "шт"  # Можно хранить unit в ProjectItem при необходимости

            return [
                type_str,
                name,
                code,
                unit,
                f"{item.unit_price:,.0f}".replace(",", " "),
                str(item.quantity),
                f"{item.total_price:,.0f}".replace(",", " "),
            ][index.column()]

        if role == Qt.ItemDataRole.TextAlignmentRole:
            align_map = {
                0: Qt.AlignmentFlag.AlignCenter,
                1: Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                2: Qt.AlignmentFlag.AlignCenter,
                3: Qt.AlignmentFlag.AlignCenter,
                4: Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                5: Qt.AlignmentFlag.AlignCenter,
                6: Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            }
            return align_map.get(index.column())

        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
        ):
            return self.headers[section]
        return None


class ProjectDialog(QDialog):
    project_accepted = pyqtSignal(Project)

    def __init__(self, parent=None, project: Project = None, db_manager=None):
        super().__init__(parent)
        self.project = project or Project(name="")
        self.db_manager = db_manager
        self.items = list(self.project.items)  # Рабочая копия

        self.assembly_service = AssemblyService(db_manager) if db_manager else None
        self.component_service = ComponentService(db_manager) if db_manager else None

        self.setWindowTitle(
            f"Проект: {self.project.name}" if self.project.id else "Новый проект"
        )
        self.resize(1000, 650)
        self.setup_ui()
        self.refresh_table()

    def setup_ui(self):
        layout = QVBoxLayout()

        # === Шапка проекта ===
        h1 = QHBoxLayout()
        self.name_edit = QLineEdit(self.project.name)
        self.name_edit.setPlaceholderText("Название проекта *")
        h1.addWidget(QLabel("Название:"))
        h1.addWidget(self.name_edit)
        layout.addLayout(h1)

        self.desc_edit = QTextEdit(self.project.description or "")
        self.desc_edit.setPlaceholderText("Описание проекта (необязательно)")
        self.desc_edit.setMaximumHeight(60)
        layout.addWidget(QLabel("Описание:"))
        layout.addWidget(self.desc_edit)

        # === Таблица состава ===
        layout.addWidget(QLabel("Состав проекта:"))
        self.table = QTableView()
        self.model = ProjectItemsModel(self.items)
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_context_menu)
        layout.addWidget(self.table)

        # Кнопки управления составом
        btn_layout = QHBoxLayout()
        btn_add_asm = QPushButton("➕ Добавить сборку")
        btn_add_comp = QPushButton("➕ Добавить компонент")
        btn_remove = QPushButton("🗑 Удалить выбранное")

        btn_add_asm.clicked.connect(self.on_add_assembly)
        btn_add_comp.clicked.connect(self.on_add_component)
        btn_remove.clicked.connect(self.on_remove_selected)

        btn_layout.addWidget(btn_add_asm)
        btn_layout.addWidget(btn_add_comp)
        btn_layout.addWidget(btn_remove)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # === Итого ===
        self.lbl_total = QLabel()
        self.lbl_total.setStyleSheet(
            "font-weight:bold; font-size:14pt; padding:8px; background:#e8f5e9; border-radius:4px;"
        )
        layout.addWidget(self.lbl_total)

        # === Кнопки диалога ===
        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self.on_save)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

        self.setLayout(layout)

    def refresh_table(self):
        """Обновляет модель и пересчитывает итого."""
        self.model.beginResetModel()
        self.model.items = self.items
        self.model.endResetModel()

        total = sum(item.total_price for item in self.items)
        self.lbl_total.setText(f"  ИТОГО: {math.ceil(total):,} ₽".replace(",", " "))

    # === Добавление сборок ===
    def on_add_assembly(self):
        if not self.assembly_service:
            return

        assemblies = self.assembly_service.get_all_assemblies()
        if not assemblies:
            QMessageBox.information(
                self, "Нет сборок", "Сначала создайте сборки во вкладке «Сборки»."
            )
            return

        names = [
            f"[{a.code}] {a.name} ({a.total_cost:,} ₽)".replace(",", " ")
            for a in assemblies
        ]
        selected, ok = QInputDialog.getItem(
            self, "Выбор сборки", "Сборка:", names, editable=False
        )
        if ok and selected:
            idx = names.index(selected)
            asm = assemblies[idx]

            qty, ok2 = QInputDialog.getDouble(
                self,
                "Количество",
                f"Сколько шт. сборки '{asm.code}'?",
                1.0,
                0.01,
                9999,
                2,
            )
            if ok2:
                # Проверяем, есть ли уже эта сборка в проекте
                existing = next(
                    (i for i in self.items if i.assembly_id == asm.id), None
                )
                if existing:
                    existing.quantity += qty
                else:
                    self.items.append(
                        ProjectItem(
                            assembly_id=asm.id,
                            quantity=qty,
                            assembly_name=asm.name,
                            assembly_code=asm.code,
                            unit_price=asm.total_cost,
                        )
                    )
                self.refresh_table()

    # === Добавление компонентов ===
    def on_add_component(self):
        if not self.component_service:
            return

        from ui.dialogs.component_selector_dialog import ComponentSelectorDialog

        dialog = ComponentSelectorDialog(self, self.db_manager)
        if dialog.exec() and dialog.selected_components:
            qty, ok = QInputDialog.getDouble(
                self,
                "Количество",
                f"Укажите кол-во для {len(dialog.selected_components)} выбранных позиций:",
                1.0,
                0.01,
                99999,
                2,
            )
            if ok:
                for comp in dialog.selected_components:
                    existing = next(
                        (i for i in self.items if i.component_id == comp.id), None
                    )
                    if existing:
                        existing.quantity += qty
                    else:
                        self.items.append(
                            ProjectItem(
                                component_id=comp.id,
                                quantity=qty,
                                component_name=comp.name,
                                component_article=comp.article,
                                unit_price=comp.price,
                            )
                        )
                self.refresh_table()

    # === Удаление ===
    def on_remove_selected(self):
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            return
        row = indexes[0].row()
        del self.items[row]
        self.refresh_table()

    # === Контекстное меню (изменение количества) ===
    def show_context_menu(self, pos):
        index = self.table.indexAt(pos)
        if not index.isValid():
            return

        item = self.items[index.row()]
        menu = QMenu(self)

        # ✅ Показываем только для сборок
        if item.is_assembly:
            act_view = QAction("📋 Показать состав сборки", self)
            menu.addAction(act_view)
            menu.addSeparator()

        act_qty = QAction("✏️ Изменить количество", self)
        act_del = QAction("🗑 Удалить", self)
        menu.addAction(act_qty)
        menu.addSeparator()
        menu.addAction(act_del)

        action = menu.exec(self.table.viewport().mapToGlobal(pos))
        row = index.row()

        if item.is_assembly and action == act_view:
            self._show_assembly_contents(item)
        elif action == act_qty:
            new_qty, ok = QInputDialog.getDouble(
                self,
                "Изменить количество",
                f"Новое количество:",
                item.quantity,
                0.01,
                99999,
                2,
            )
            if ok and new_qty > 0:
                item.quantity = new_qty
                self.refresh_table()
        elif action == act_del:
            del self.items[row]
            self.refresh_table()

    def _show_assembly_contents(self, item: ProjectItem):
        """Показывает состав сборки в отдельном окне с ТАБЛИЦЕЙ."""
        if not self.assembly_service or not item.assembly_id:
            return

        assemblies = self.assembly_service.get_all_assemblies()
        asm = next((a for a in assemblies if a.id == item.assembly_id), None)

        if not asm:
            QMessageBox.warning(self, "Ошибка", "Сборка не найдена в каталоге.")
            return

        # Создаём модальное окно
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Состав: {asm.code} - {asm.name}")
        dialog.resize(800, 500)
        layout = QVBoxLayout(dialog)

        # Заголовок
        header_lbl = QLabel(f"<b>{asm.code}</b> — {asm.name}")
        header_lbl.setStyleSheet("font-size: 14pt; padding: 5px;")
        layout.addWidget(header_lbl)

        if asm.description:
            desc_lbl = QLabel(f"Описание: {asm.description}")
            desc_lbl.setWordWrap(True)
            layout.addWidget(desc_lbl)

        # Таблица состава
        table = QTableView()
        model = QStandardItemModel()
        model.setHorizontalHeaderLabels(
            ["Компонент", "Артикул", "Кол-во", "Цена за ед.", "Сумма"]
        )

        for ai in asm.items:
            comp = ai.component
            subtotal = comp.price * ai.quantity
            model.appendRow(
                [
                    QStandardItem(comp.name),
                    QStandardItem(comp.article),
                    QStandardItem(str(ai.quantity)),
                    QStandardItem(f"{comp.price:,.0f}".replace(",", " ")),
                    QStandardItem(f"{subtotal:,.0f}".replace(",", " ")),
                ]
            )

        table.setModel(model)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        layout.addWidget(table)

        # Итого
        total_lbl = QLabel(
            f"ИТОГО за сборку: <b>{asm.total_cost:,} ₽</b>".replace(",", " ")
        )
        total_lbl.setStyleSheet(
            "font-size: 12pt; font-weight: bold; padding: 10px; background: #e8f5e9; border-radius: 5px;"
        )
        layout.addWidget(total_lbl)

        qty_lbl = QLabel(
            f"В проекте: {item.quantity} шт. × {asm.total_cost:,} ₽ = <b>{item.total_price:,} ₽</b>".replace(
                ",", " "
            )
        )
        qty_lbl.setStyleSheet("font-size: 11pt; color: #d35400; padding: 5px;")
        layout.addWidget(qty_lbl)

        # Кнопка закрытия
        btn_close = QPushButton("Закрыть")
        btn_close.clicked.connect(dialog.accept)
        layout.addWidget(btn_close)

        dialog.exec()

    # === Сохранение ===
    def on_save(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Ошибка", "Название проекта обязательно.")
            return

        self.project.name = name
        self.project.description = self.desc_edit.toPlainText().strip() or None
        self.project.items = self.items

        logger.info(f"Сохранение проекта: {name}, позиций: {len(self.items)}")
        self.project_accepted.emit(self.project)
        self.accept()
