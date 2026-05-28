# ui/dialogs/component_dialog.py
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QComboBox,
    QDoubleSpinBox,
    QTextEdit,
    QPushButton,
    QMessageBox,
)
from PyQt6.QtCore import pyqtSignal
from models.component import Component
from typing import List

class ComponentDialog(QDialog):
    # Сигнал: передаёт готовый объект Component при нажатии "Сохранить"
    component_accepted = pyqtSignal(Component)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Добавить компонент")
        self.resize(500, 400)
        
        self.current_id = None
        self.edit_mode = False

        self.setup_ui()
        self.setup_connections()

    def setup_ui(self):
        layout = QVBoxLayout()

        # Наименование
        layout.addWidget(QLabel("Наименование *"))
        self.name_edit = QLineEdit()
        layout.addWidget(self.name_edit)

        # Производитель
        layout.addWidget(QLabel("Производитель"))
        self.manufacturer_combo = QComboBox()
        self.manufacturer_combo.setEditable(True)  # Можно вписать нового
        layout.addWidget(self.manufacturer_combo)

        # Категория
        layout.addWidget(QLabel("Категория"))
        self.category_combo = QComboBox()
        # self.category_combo.addItems(
        #     [
        #         "Автоматика",
        #         "Коммутация",
        #         "Питание",
        #         "Шкафы/Корпуса",
        #         "Кабель/Провод",
        #         "Датчики",
        #         "Другое",
        #     ]
        # )
        self.category_combo.setEditable(True)  # Можно ввести свою
        layout.addWidget(self.category_combo)

        # Артикул
        layout.addWidget(QLabel("Артикул *"))
        self.article_edit = QLineEdit()
        layout.addWidget(self.article_edit)

        # Внутренний ID (опционально)
        layout.addWidget(QLabel("Внутренний ID"))
        self.internal_id_edit = QLineEdit()
        layout.addWidget(self.internal_id_edit)

        # Единица измерения
        layout.addWidget(QLabel("Единица измерения *"))
        self.unit_combo = QComboBox()
        self.unit_combo.addItems(["шт", "м", "кг", "л", "комплект"])
        self.unit_combo.setEditable(True)  # можно ввести своё
        layout.addWidget(self.unit_combo)

        # Цена
        layout.addWidget(QLabel("Цена за единицу *"))
        self.price_spin = QDoubleSpinBox()
        self.price_spin.setRange(0.01, 9999999.99)
        self.price_spin.setDecimals(2)
        self.price_spin.setPrefix("₽ ")
        layout.addWidget(self.price_spin)

        # Описание
        layout.addWidget(QLabel("Описание"))
        self.description_edit = QTextEdit()
        self.description_edit.setMaximumHeight(80)
        layout.addWidget(self.description_edit)

        # Кнопки
        button_layout = QHBoxLayout()
        self.save_button = QPushButton("Сохранить")
        self.cancel_button = QPushButton("Отмена")
        button_layout.addWidget(self.save_button)
        button_layout.addWidget(self.cancel_button)
        layout.addLayout(button_layout)

        self.setLayout(layout)

    def set_manufacturers(self, manufacturers: List[str]):
        """Заполняет выпадающий список производителями из БД."""
        self.manufacturer_combo.clear()
        if manufacturers:
            self.manufacturer_combo.addItems(manufacturers)

    def setup_connections(self):
        self.save_button.clicked.connect(self.on_save)
        self.cancel_button.clicked.connect(self.reject)

    def on_save(self):
        """Проверяет ввод и отправляет сигнал с компонентом."""
        name = self.name_edit.text().strip()
        article = self.article_edit.text().strip()
        unit = self.unit_combo.currentText().strip()

        if not name:
            QMessageBox.warning(self, "Ошибка", "Поле 'Наименование' обязательно.")
            return
        if not article:
            QMessageBox.warning(self, "Ошибка", "Поле 'Артикул' обязательно.")
            return
        if not unit:
            QMessageBox.warning(self, "Ошибка", "Поле 'Единица измерения' обязательно.")
            return

        # Создаём объект Component
        comp = Component(
            id=self.current_id,
            name=name,
            manufacturer=self.manufacturer_combo.currentText().strip() or None,
            category=self.category_combo.currentText().strip() or None,
            article=article,
            internal_id=self.internal_id_edit.text().strip() or None,
            unit=unit,
            price=self.price_spin.value(),
            description=self.description_edit.toPlainText().strip() or None,
        )

        # Отладка: видно в консоли
        print(f"📦 Отправляем компонент: ID={comp.id}, Name={comp.name}")

        # Отправляем сигнал и закрываем окно
        self.component_accepted.emit(comp)
        self.accept()

    def set_edit_data(self, component: Component):
        """Переключает диалог в режим редактирования и заполняет поля."""
        
        self.current_id = component.id
        self.edit_mode = True
        self.setWindowTitle("Редактировать компонент")
        self.save_button.setText("Сохранить изменения")

        self.name_edit.setText(component.name)
        self.manufacturer_combo.setEditText(component.manufacturer or "")
        self.category_combo.setEditText(component.category or "")
        self.article_edit.setText(component.article)
        self.internal_id_edit.setText(component.internal_id or "")
        self.unit_combo.setEditText(component.unit)
        self.price_spin.setValue(component.price)
        self.description_edit.setText(component.description or "")        

    def set_categories(self, categories: List[str]):
        """Заполняет выпадающий список категориями из БД."""
        self.category_combo.clear()
        if categories:
            self.category_combo.addItems(categories)