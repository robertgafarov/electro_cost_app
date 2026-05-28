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
    QMessageBox,
    QInputDialog,
    QDialogButtonBox,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QStandardItemModel, QStandardItem
import math
from models.assembly import Assembly, AssemblyItem
from models.component import Component


class AssemblyDialog(QDialog):
    assembly_accepted = pyqtSignal(Assembly)

    def __init__(self, parent=None, assembly: Assembly = None):
        super().__init__(parent)
        self.assembly = assembly or Assembly(code="", name="")
        self.is_edit = self.assembly.id is not None
        self.items = list(self.assembly.items)  # Копия списка позиций

        self.setWindowTitle(
            "Редактировать сборку" if self.is_edit else "Создать сборку"
        )
        self.resize(900, 600)
        self.setup_ui()
        self.refresh_table()

    def setup_ui(self):
        main_layout = QVBoxLayout()

        # Шапка
        h1 = QHBoxLayout()
        self.code_edit = QLineEdit()
        self.code_edit.setPlaceholderText("Код (напр. ШУ1)")
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Название сборки")
        self.desc_edit = QTextEdit()
        self.desc_edit.setPlaceholderText("Описание")
        self.desc_edit.setMaximumHeight(60)

        h1.addWidget(QLabel("Код:"))
        h1.addWidget(self.code_edit)
        h1.addWidget(QLabel("Название:"))
        h1.addWidget(self.name_edit)
        main_layout.addLayout(h1)
        main_layout.addWidget(QLabel("Описание:"))
        main_layout.addWidget(self.desc_edit)

        # Таблица состава
        self.table = QTableView()
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        # Подключаем двойной клик для редактирования количества
        self.table.doubleClicked.connect(self.on_edit_quantity)
        main_layout.addWidget(QLabel("Состав сборки:"))
        main_layout.addWidget(self.table)

        # Кнопки управления составом
        h2 = QHBoxLayout()
        btn_add = QPushButton(" Добавить компонент")
        btn_remove = QPushButton(" Удалить выбранное")
        btn_add.clicked.connect(self.on_add_component)
        btn_remove.clicked.connect(self.on_remove_selected)
        h2.addWidget(btn_add)
        h2.addWidget(btn_remove)
        h2.addStretch()
        main_layout.addLayout(h2)

        # Итого
        self.lbl_total = QLabel("Итого: 0 ₽")
        self.lbl_total.setStyleSheet("font-weight:bold; font-size:14pt; padding:5px;")
        main_layout.addWidget(self.lbl_total)

        # Кнопки диалога
        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self.on_save)
        btns.rejected.connect(self.reject)
        main_layout.addWidget(btns)

        self.setLayout(main_layout)
        self.fill_fields()

    def on_edit_quantity(self, index):
        """Редактирование количества по двойному клику."""
        if index.column() != 3:  # Колонка "Кол-во"
            return

        row = index.row()
        if row >= len(self.items):
            return

        item = self.items[row]
        new_qty, ok = QInputDialog.getDouble(
            self,
            "Изменить количество",
            f"Новое количество {item.component.unit}:",
            item.quantity,
            0.01,
            99999,
            2,
        )
        if ok and new_qty > 0:
            item.quantity = new_qty
            self.refresh_table()

    def fill_fields(self):
        self.code_edit.setText(self.assembly.code)
        self.name_edit.setText(self.assembly.name)
        self.desc_edit.setText(self.assembly.description or "")

    def refresh_table(self):
        model = QStandardItemModel()
        model.setHorizontalHeaderLabels(
            ["Компонент", "Ед.изм", "Цена", "Кол-во", "Сумма"]
        )

        total = 0.0
        for item in self.items:
            comp = item.component
            row_sum = comp.price * item.quantity
            total += row_sum
            model.appendRow(
                [
                    QStandardItem(f"{comp.name} ({comp.article})"),
                    QStandardItem(comp.unit),
                    QStandardItem(f"{comp.price:.2f}"),
                    QStandardItem(str(item.quantity)),
                    QStandardItem(f"{row_sum:.2f}"),
                ]
            )

        self.table.setModel(model)
        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        self.table.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.ResizeMode.ResizeToContents
        )
        self.lbl_total.setText(f"Итого: {math.ceil(total):,} ₽".replace(",", " "))

    # высплывающее окно добавления компонентов
    # def on_add_component(self):
    #     from services.component_service import ComponentService

    #     # Простой выбор через диалог поиска (можно заменить на более сложный список)
    #     service = ComponentService(
    #         self.parent().db_manager if hasattr(self.parent(), "db_manager") else None
    #     )
    #     comps = service.get_all_components()

    #     items = [f"{c.name} | {c.article} | {c.price:.2f} ₽" for c in comps]
    #     if not items:
    #         QMessageBox.warning(
    #             self, "Каталог пуст", "Сначала добавьте компоненты в справочник."
    #         )
    #         return

    #     selected, ok = QInputDialog.getItem(
    #         self, "Выбор компонента", "Компонент:", items
    #     )
    #     if ok and selected:
    #         comp = comps[items.index(selected)]
    #         qty, ok2 = QInputDialog.getDouble(
    #             self,
    #             "Количество",
    #             f"Сколько {comp.unit} добавить?",
    #             1.0,
    #             0.01,
    #             99999,
    #             2,
    #         )
    #         if ok2:
    #             # Проверяем, есть ли уже в сборке
    #             existing = next(
    #                 (i for i in self.items if i.component_id == comp.id), None
    #             )
    #             if existing:
    #                 existing.quantity += qty
    #             else:
    #                 self.items.append(
    #                     AssemblyItem(
    #                         id=None,
    #                         assembly_id=self.assembly.id or 0,
    #                         component_id=comp.id,
    #                         quantity=qty,
    #                         component=comp,
    #                     )
    #                 )
    #             self.refresh_table()

    # полноценное окно добавления компонентов
    def on_add_component(self):
        from ui.dialogs.component_selector_dialog import ComponentSelectorDialog
        from PyQt6.QtWidgets import QInputDialog

        dialog = ComponentSelectorDialog(
            self,
            self.parent().db_manager if hasattr(self.parent(), "db_manager") else None,
        )

        if dialog.exec() and dialog.selected_components:
            # Запрашиваем количество ОДИН раз для всех выделенных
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
                            AssemblyItem(
                                id=None,
                                assembly_id=self.assembly.id or 0,
                                component_id=comp.id,
                                quantity=qty,
                                component=comp,
                            )
                        )
                self.refresh_table()

    def on_remove_selected(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        idx = rows[0].row()
        del self.items[idx]
        self.refresh_table()

    def on_save(self):
        code = self.code_edit.text().strip()
        name = self.name_edit.text().strip()
        if not code or not name:
            QMessageBox.warning(self, "Ошибка", "Код и Название обязательны.")
            return

        self.assembly.code = code
        self.assembly.name = name
        self.assembly.description = self.desc_edit.toPlainText().strip()
        self.assembly.items = self.items

        self.assembly_accepted.emit(self.assembly)
        self.accept()
