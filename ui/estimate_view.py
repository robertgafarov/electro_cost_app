from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton


class EstimateView(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        layout = QVBoxLayout()
        btn_export = QPushButton("Экспорт в Excel")
        layout.addWidget(btn_export)
        self.setLayout(layout)
