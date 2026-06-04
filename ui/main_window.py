from PyQt6.QtWidgets import QMainWindow, QTabWidget, QStatusBar, QPushButton
from ui.components_view import ComponentsView
from ui.assemblies_view import AssembliesView
from ui.parser_view import ParserView
from ui.projects_view import ProjectsView
from utils.status_bar_manager import StatusBarManager
from PyQt6.QtCore import pyqtSignal
import sys
from pathlib import Path


def get_resource_path(relative_path: str) -> Path:
    """Работает и из исходников, и из exe."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / relative_path
    return Path(__file__).parent.parent / relative_path


class MainWindow(QMainWindow):
    # Сигнал для уведомления об изменении каталога компонентов
    components_changed = pyqtSignal()

    def __init__(self, db_manager):
        super().__init__()
        self.setWindowTitle("Калькулятор проекта")
        self.resize(1024, 768)

        self.db_manager = db_manager
        self.status_manager = None 

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.components_view = ComponentsView(db_manager)
        self.assemblies_view = AssembliesView(db_manager)
        self.projects_view = ProjectsView(db_manager)
        self.parser_view = ParserView(db_manager)
        self.parser_view.set_components_view(self.components_view)
        self.assemblies_view.set_components_view(self.components_view)
        
        self.tabs.setTabPosition(QTabWidget.TabPosition.West)  # Вкладки слева
        self.tabs.addTab(self.projects_view, "Проекты")
        self.tabs.addTab(self.assemblies_view, "Сборки")
        self.tabs.addTab(self.components_view, "Компоненты")
        self.tabs.addTab(self.parser_view, "Парсер")
        self.tabs.currentChanged.connect(self._on_tab_changed)

        self.projects_view.set_assemblies_view(self.assemblies_view)

        self.status_bar = QStatusBar()

        # === Кнопка настроек ===
        # from PyQt6.QtWidgets import QPushButton
        # from ui.dialogs.settings_dialog import SettingsDialog

        btn_settings = QPushButton("⚙️")
        btn_settings.setToolTip("Настройки")
        btn_settings.setFixedSize(40, 30)
        btn_settings.clicked.connect(self._open_settings)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.addPermanentWidget(btn_settings)  # Кнопка справа в статус-баре

         # Создаём менеджер статус-бара
        self.status_manager = StatusBarManager(self.status_bar)
        self.status_manager.update_context("Готово к работе")

        # Передаём статус-менеджер во view для обратной связи
        self.projects_view.set_status_manager(self.status_manager)
        self.assemblies_view.set_status_manager(self.status_manager)
        self.components_view.set_status_manager(self.status_manager)
        self.parser_view.set_status_manager(self.status_manager)

        

    def _open_settings(self):
        """Открывает диалог настроек."""
        from ui.dialogs.settings_dialog import SettingsDialog

        dialog = SettingsDialog(self)
        dialog.settings_changed.connect(self._on_settings_changed)
        dialog.exec()

    def _on_settings_changed(self):
        """Применяет изменения настроек (пока только тема)."""
        from utils.settings_manager import SettingsManager
        from config.settings import APP_DATA_DIR
        from PyQt6.QtWidgets import QApplication

        manager = SettingsManager(APP_DATA_DIR)
        settings = manager.load()

        # Загружаем новую тему
        theme_file = f"resources/themes/{settings.theme}.qss"
        qss_path = get_resource_path(theme_file)

        if qss_path.exists():
            with open(qss_path, "r", encoding="utf-8") as f:
                QApplication.instance().setStyleSheet(f.read())
            print(f"✅ Тема переключена на '{settings.theme}'")

    def _on_tab_changed(self, index: int):
        """Обновляет контекст статус-бара при переключении вкладки."""
        tab_text = self.tabs.tabText(index)
        
        if tab_text == "Проекты":
            count = len(self.projects_view.projects) if hasattr(self.projects_view, 'projects') else 0
            self.status_manager.update_context(f"Вкладка: Проекты ({count})")
        elif tab_text == "Сборки":
            count = len(self.assemblies_view.assemblies) if hasattr(self.assemblies_view, 'assemblies') else 0
            self.status_manager.update_context(f"Вкладка: Сборки ({count})")
        elif tab_text == "Компоненты":
            count = len(self.components_view.components) if hasattr(self.components_view, 'components') else 0
            self.status_manager.update_context(f"Вкладка: Компоненты ({count})")
