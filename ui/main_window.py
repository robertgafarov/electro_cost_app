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
        self.setWindowTitle("Калькулятор стоимости")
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
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Готово")