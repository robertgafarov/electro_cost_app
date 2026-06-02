from PyQt6.QtWidgets import QMainWindow, QTabWidget, QStatusBar
from ui.components_view import ComponentsView
from ui.assemblies_view import AssembliesView
from ui.projects_view import ProjectsView
from PyQt6.QtCore import pyqtSignal

class MainWindow(QMainWindow):
    # Сигнал для уведомления об изменении каталога компонентов
    components_changed = pyqtSignal() 

    def __init__(self, db_manager):
        super().__init__()
        self.setWindowTitle("Калькулятор проекта")
        self.resize(1024, 768)

        self.db_manager = db_manager

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.components_view = ComponentsView(db_manager)
        self.assemblies_view = AssembliesView(db_manager)
        self.projects_view = ProjectsView(db_manager)
        self.assemblies_view.set_components_view(self.components_view)
        

        self.tabs.setTabPosition(QTabWidget.TabPosition.West) # Вкладки слева
        self.tabs.addTab(self.projects_view, "Проекты")
        self.tabs.addTab(self.assemblies_view, "Сборки")
        self.tabs.addTab(self.components_view, "Компоненты")
        
        self.projects_view.set_assemblies_view(self.assemblies_view)

        self.status_bar = QStatusBar()

        # === Кнопка настроек ===
        from PyQt6.QtWidgets import QPushButton
        from ui.dialogs.settings_dialog import SettingsDialog
        
        btn_settings = QPushButton("⚙️")
        btn_settings.setToolTip("Настройки")
        btn_settings.setFixedSize(40, 30)
        btn_settings.clicked.connect(self._open_settings)
        
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.addPermanentWidget(btn_settings)  # Кнопка справа в статус-баре
        self.status_bar.showMessage("Готово")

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
        
        manager = SettingsManager(APP_DATA_DIR)
        settings = manager.load()
        
        # Применяем тему (пока используем один файл, в Фазе 3 разделим на light/dark)
        app = self.window().windowHandle()
        if app:
            from PyQt6.QtWidgets import QApplication
            from pathlib import Path
            import sys
            
            def get_resource_path(relative_path: str) -> Path:
                if getattr(sys, 'frozen', False):
                    return Path(sys._MEIPASS) / relative_path
                return Path(__file__).parent.parent / relative_path
            
            qss_path = get_resource_path("style.qss")
            if qss_path.exists():
                with open(qss_path, 'r', encoding='utf-8') as f:
                    QApplication.instance().setStyleSheet(f.read())