# dialogs/settings_dialog.py

from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QPushButton,
    QLineEdit,
    QFileDialog,
    QMessageBox,
    QWidget,
)
from PyQt6.QtCore import pyqtSignal
import shutil
import os
import sys

# Добавляем корневую папку проекта в путь, чтобы видеть models
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models.settings_model import SettingsModel


class SettingsDialog(QDialog):
    settings_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Настройки Electro Cost")
        self.setFixedSize(450, 300)
        self.settings_model = SettingsModel()
        self.init_ui()
        self.load_settings_to_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(15)

        # --- Тема ---
        theme_layout = QHBoxLayout()
        theme_layout.addWidget(QLabel("Тема оформления:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Светлая", "Темная"])
        theme_layout.addWidget(self.theme_combo)
        layout.addLayout(theme_layout)

        # --- База Данных ---
        db_layout = QVBoxLayout()
        db_layout.addWidget(QLabel("Путь к базе данных (.db):"))

        self.db_path_input = QLineEdit()
        self.db_path_input.setReadOnly(True)
        db_layout.addWidget(self.db_path_input)

        btn_select_db = QPushButton("Выбрать файл...")
        btn_select_db.clicked.connect(self.select_db_file)
        db_layout.addWidget(btn_select_db)

        layout.addLayout(db_layout)

        # --- Резервное копирование ---
        backup_layout = QHBoxLayout()
        btn_backup = QPushButton("Бэкап")
        btn_backup.clicked.connect(self.create_backup)
        btn_restore = QPushButton("Восстановить")
        btn_restore.clicked.connect(self.restore_backup)

        backup_layout.addWidget(btn_backup)
        backup_layout.addWidget(btn_restore)
        layout.addLayout(backup_layout)

        # --- Сохранить ---
        btn_save = QPushButton("Применить")
        btn_save.clicked.connect(self.apply_and_close)
        layout.addWidget(btn_save)

        self.setLayout(layout)

    def load_settings_to_ui(self):
        theme = self.settings_model.get_theme()
        self.theme_combo.setCurrentText("Светлая" if theme == "light" else "Темная")
        self.db_path_input.setText(self.settings_model.get_db_path())

    def select_db_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите базу данных", "", "SQLite Files (*.db)"
        )
        if file_path:
            self.db_path_input.setText(file_path)

    def apply_and_close(self):
        """Сохраняет настройки и перезапускает приложение при изменении пути БД."""
        new_theme = "light" if self.theme_combo.currentText() == "Светлая" else "dark"
        old_theme = self.settings_model.get_theme()
        self.settings_model.set_theme(new_theme)

        new_path = self.db_path_input.text()
        old_path = self.settings_model.get_db_path()
        
        db_changed = False
        
        if new_path and new_path != old_path:
            if os.path.exists(new_path):
                self.settings_model.set_db_path(new_path)
                db_changed = True
            else:
                QMessageBox.warning(self, "Ошибка", "Файл не найден!")
                return

        self.settings_changed.emit()
        self.accept()
        
        # Если изменился путь к БД — перезапускаем приложение
        if db_changed:
            from utils.app_launcher import restart_application
            QMessageBox.information(
                self, "Перезапуск",
                "Путь к базе данных изменён.\nПриложение будет перезапущено."
            )
            restart_application()

    def create_backup(self):
        db_path = self.settings_model.get_db_path()
        if not os.path.exists(db_path):
            QMessageBox.warning(self, "Ошибка", "База не найдена.")
            return
        save_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить копию", "", "SQLite Files (*.db)"
        )
        if save_path:
            try:
                shutil.copy2(db_path, save_path)
                QMessageBox.information(self, "Успех", "Копия создана!")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", str(e))

    def restore_backup(self):
        backup_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите копию", "", "SQLite Files (*.db)"
        )
        if backup_path:
            reply = QMessageBox.question(
                self,
                "Подтверждение",
                "Заменить текущую базу?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                db_path = self.settings_model.get_db_path()
                try:
                    shutil.copy2(backup_path, db_path)
                    QMessageBox.information(self, "Успех", "База восстановлена!")
                    self.settings_changed.emit()
                    self.accept()
                except Exception as e:
                    QMessageBox.critical(self, "Ошибка", str(e))
