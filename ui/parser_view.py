# ui/parser_view.py

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QFileDialog,
    QTableView,
    QHeaderView,
    QComboBox,
    QSpinBox,
    QMessageBox,
    QGroupBox,
    QFormLayout,
    QCheckBox,
)
from PyQt6.QtCore import Qt, QAbstractTableModel
from utils.excel_parser import ExcelParser
from utils.pdf_parser import PDFParser
from services.component_service import ComponentService
from models.component import Component
from pathlib import Path
import logging

logger = logging.getLogger("ElectroSmeta.UI.ParserView")


class PreviewTableModel(QAbstractTableModel):
    """Модель для предпросмотра сырых данных из Excel."""

    def __init__(self, data: list = None):
        super().__init__()
        self.data = data or []

    def rowCount(self, parent=None):
        return len(self.data)

    def columnCount(self, parent=None):
        return max(len(row) for row in self.data) if self.data else 0

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            row = self.data[index.row()]
            if index.column() < len(row):
                return row[index.column()]
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        """Нумерация строк и колонок с 1 (как в Excel)."""
        if role == Qt.ItemDataRole.DisplayRole:
            if orientation == Qt.Orientation.Horizontal:
                return str(section + 1)  # Колонки: 1, 2, 3...
            elif orientation == Qt.Orientation.Vertical:
                return str(section + 1)  # Строки: 1, 2, 3...
        return None


class ParsedTableModel(QAbstractTableModel):
    """Модель для предпросмотра распарсенных компонентов (редактируемая)."""

    def __init__(self, components: list = None):
        super().__init__()
        self.components = components or []
        self.headers = ["Наименование", "Артикул", "Производитель", "Цена", "Ед. изм."]

    def rowCount(self, parent=None):
        return len(self.components)

    def columnCount(self, parent=None):
        return len(self.headers)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            comp = self.components[index.row()]
            field_map = ["name", "article", "manufacturer", "price", "unit"]
            return comp.get(field_map[index.column()], "")
        return None

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        if role == Qt.ItemDataRole.EditRole:
            comp = self.components[index.row()]
            field_map = ["name", "article", "manufacturer", "price", "unit"]
            comp[field_map[index.column()]] = value
            return True
        return False

    def flags(self, index):
        return (
            Qt.ItemFlag.ItemIsEditable
            | Qt.ItemFlag.ItemIsEnabled
            | Qt.ItemFlag.ItemIsSelectable
        )

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if (
            role == Qt.ItemDataRole.DisplayRole
            and orientation == Qt.Orientation.Horizontal
        ):
            return self.headers[section]
        return None


class ParserView(QWidget):
    """Вкладка парсера Excel/PDF файлов."""

    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.component_service = ComponentService(db_manager)
        self.parser: ExcelParser = None
        self.status_manager = None

        self.init_ui()

    def set_status_manager(self, status_manager):
        """Получает ссылку на менеджер статус-бара."""
        self.status_manager = status_manager

    def set_components_view(self, components_view):
        """Сохраняет ссылку на ComponentsView для обновления после импорта."""
        self.components_view = components_view

    def init_ui(self):
        layout = QVBoxLayout()

        # === Шаг 1: Выбор файла ===
        file_group = QGroupBox("Шаг 1: Выберите файл")
        file_layout = QHBoxLayout()

        self.file_label = QLabel("Файл не выбран")
        btn_select_file = QPushButton("📁 Выбрать Excel файл")
        btn_select_file.clicked.connect(self.select_file)

        file_layout.addWidget(self.file_label, stretch=1)
        file_layout.addWidget(btn_select_file)
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)

        # === Шаг 2: Предпросмотр сырых данных ===
        preview_group = QGroupBox("Шаг 2: Предпросмотр данных")
        preview_layout = QVBoxLayout()

        self.preview_table = QTableView()
        self.preview_table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        preview_layout.addWidget(self.preview_table)

        preview_group.setLayout(preview_layout)
        layout.addWidget(preview_group)

        # === Шаг 3: Настройка маппинга ===
        mapping_group = QGroupBox("Шаг 3: Настройка колонок")
        mapping_layout = QFormLayout()

        self.header_row_spin = QSpinBox()
        self.header_row_spin.setMinimum(1)
        self.header_row_spin.setValue(1)
        mapping_layout.addRow("Строка заголовков:", self.header_row_spin)

        self.data_start_spin = QSpinBox()
        self.data_start_spin.setMinimum(1)
        self.data_start_spin.setValue(2)
        mapping_layout.addRow("Первая строка данных:", self.data_start_spin)

        # Выпадающие списки для маппинга колонок
        self.col_name_combo = QComboBox()
        self.col_article_combo = QComboBox()
        self.col_manufacturer_combo = QComboBox()
        self.col_price_combo = QComboBox()
        self.col_unit_combo = QComboBox()

        mapping_layout.addRow("Колонка 'Наименование':", self.col_name_combo)
        mapping_layout.addRow("Колонка 'Артикул':", self.col_article_combo)
        mapping_layout.addRow("Колонка 'Производитель':", self.col_manufacturer_combo)
        mapping_layout.addRow("Колонка 'Цена':", self.col_price_combo)
        mapping_layout.addRow("Колонка 'Ед. изм.':", self.col_unit_combo)

        btn_parse = QPushButton("🔍 Анализировать")
        btn_parse.clicked.connect(self.parse_file)
        mapping_layout.addRow(btn_parse)

        mapping_group.setLayout(mapping_layout)
        layout.addWidget(mapping_group)

        # === Шаг 4: Результат парсинга ===
        result_group = QGroupBox("Шаг 4: Результат (можно редактировать)")
        result_layout = QVBoxLayout()

        self.parsed_table = QTableView()
        self.parsed_table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        result_layout.addWidget(self.parsed_table)

        btn_import = QPushButton("✅ Импортировать в базу")
        btn_import.clicked.connect(self.import_to_database)
        result_layout.addWidget(btn_import)

        result_group.setLayout(result_layout)
        layout.addWidget(result_group)

        self.setLayout(layout)

    def select_file(self):
        """Открывает диалог выбора файла (Excel или PDF)."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите файл", "", "Excel Files (*.xlsx *.xls);;PDF Files (*.pdf)"
        )
        
        if not file_path:
            return
        
        self.file_label.setText(file_path)
        
        # Определяем тип файла и загружаем
        suffix = Path(file_path).suffix.lower()
        
        if suffix in ['.xlsx', '.xls']:
            self.parser = ExcelParser(file_path)
        elif suffix == '.pdf':
            self.parser = PDFParser(file_path)
        else:
            QMessageBox.critical(self, "Ошибка", "Неподдерживаемый формат файла")
            return
        
        if not self.parser.load():
            QMessageBox.critical(self, "Ошибка", "Не удалось загрузить файл")
            return
        
        # Показываем предпросмотр
        preview_data = self.parser.get_preview_data(max_rows=20)
        self.preview_table.setModel(PreviewTableModel(preview_data))
        self.preview_table.resizeColumnsToContents()
        
        # Заполняем выпадающие списки колонок
        self._populate_column_combos()
        
        if self.status_manager:
            self.status_manager.show_success(f"Файл загружен: {self.parser.get_row_count()} строк")

    def _populate_column_combos(self):
        """Заполняет выпадающие списки номерами колонок (с 1, как в Excel)."""
        col_count = self.parser.get_col_count()

        for combo in [
            self.col_name_combo,
            self.col_article_combo,
            self.col_manufacturer_combo,
            self.col_price_combo,
            self.col_unit_combo,
        ]:
            combo.clear()
            combo.addItem("— не выбрано —")
            for i in range(col_count):
                # Показываем значение из строки заголовков
                header_row = self.header_row_spin.value() - 1  # Конвертируем в 0-based
                header_value = (
                    self.parser.get_row(header_row)[i]
                    if i < len(self.parser.get_row(header_row))
                    else ""
                )
                combo.addItem(
                    f"Колонка {i + 1} ({header_value[:20]})"
                )  # +1 для отображения

    def parse_file(self):
        """Запускает парсинг файла по заданному маппингу."""
        if not self.parser:
            QMessageBox.warning(self, "Ошибка", "Сначала выберите файл")
            return

        # Собираем маппинг
        col_mapping = {
            "name": self._get_selected_column(self.col_name_combo),
            "article": self._get_selected_column(self.col_article_combo),
            "manufacturer": self._get_selected_column(self.col_manufacturer_combo),
            "price": self._get_selected_column(self.col_price_combo),
            "unit": self._get_selected_column(self.col_unit_combo),
        }

        # Убираем None значения
        col_mapping = {k: v for k, v in col_mapping.items() if v is not None}

        if not col_mapping:
            QMessageBox.warning(self, "Ошибка", "Выберите хотя бы одну колонку")
            return

        # Конвертируем из 1-based (UI) в 0-based (код)
        header_row = self.header_row_spin.value() - 1
        data_start = self.data_start_spin.value() - 1

        # Парсим
        components = self.parser.extract_components(header_row, col_mapping, data_start)

        if not components:
            QMessageBox.information(
                self, "Результат", "Не найдено ни одного компонента"
            )
            return

        # Показываем результат
        self.parsed_table.setModel(ParsedTableModel(components))
        self.parsed_table.resizeColumnsToContents()

        if self.status_manager:
            self.status_manager.show_success(f"Найдено компонентов: {len(components)}")

    def _get_selected_column(self, combo: QComboBox) -> int:
        """Возвращает индекс колонки (0-based) или None."""
        idx = combo.currentIndex()
        return idx - 1 if idx > 0 else None  # idx=1 → колонка 0, idx=2 → колонка 1

    def import_to_database(self):
        """Импортирует распарсенные компоненты в базу."""
        model = self.parsed_table.model()
        if not model or not hasattr(model, "components"):
            QMessageBox.warning(self, "Ошибка", "Нет данных для импорта")
            return

        added = 0
        skipped = 0

        for comp_data in model.components:
            try:
                # Парсим цену
                price_str = (
                    comp_data.get("price", "0").replace(",", ".").replace(" ", "")
                )
                price = float(price_str) if price_str else 0.0

                # Создаём компонент
                component = Component(
                    id=None,
                    name=comp_data.get("name", ""),
                    article=comp_data.get("article", ""),
                    manufacturer=comp_data.get("manufacturer") or None,
                    category=None,
                    internal_id=None,
                    unit=comp_data.get("unit", "шт"),
                    price=price,
                    description=None,
                )

                # Добавляем в БД
                new_id = self.component_service.add_component(component)
                if new_id:
                    added += 1
                else:
                    skipped += 1

            except Exception as e:
                logger.error(f"Ошибка импорта: {e}", exc_info=True)
                skipped += 1

        QMessageBox.information(
            self, "Импорт завершён", f"✅ Добавлено: {added}\n⚠️ Пропущено: {skipped}"
        )

        if self.components_view:
            self.components_view.load_data()

        if self.status_manager:
            self.status_manager.show_success(f"Импортировано: {added} компонентов")
