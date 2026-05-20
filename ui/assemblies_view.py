from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QListWidget


class AssembliesView(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        layout = QVBoxLayout()
        self.list = QListWidget()
        layout.addWidget(self.list)

        btn_new = QPushButton("Новая сборка")
        btn_edit = QPushButton("Редактировать")
        btn_delete = QPushButton("Удалить")
        layout.addWidget(btn_new)
        layout.addWidget(btn_edit)
        layout.addWidget(btn_delete)

        self.setLayout(layout)
