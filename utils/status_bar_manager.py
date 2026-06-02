# utils/status_bar_manager.py

from PyQt6.QtWidgets import QStatusBar, QLabel
from PyQt6.QtCore import QTimer, Qt


class StatusBarManager:
    """Менеджер статус-бара с контекстом и временными сообщениями."""

    def __init__(self, status_bar: QStatusBar):
        self.status_bar = status_bar

        # Левая часть: контекст (постоянная информация)
        self.context_label = QLabel()
        self.context_label.setStyleSheet("color: #666; padding-left: 10px;")
        status_bar.addWidget(self.context_label, 1)  # stretch=1

        # Центр: временные сообщения
        self.message_label = QLabel()
        self.message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_bar.addWidget(self.message_label, 2)  # stretch=2

        # Таймер для автоскрытия сообщений
        self.clear_timer = QTimer()
        self.clear_timer.setSingleShot(True)
        self.clear_timer.timeout.connect(self._clear_message)

    def update_context(self, text: str):
        """Обновляет постоянную контекстную информацию (слева)."""
        self.context_label.setText(text)

    def show_info(self, message: str, duration_ms: int = 3000):
        """Показывает информационное сообщение."""
        self._show_message(f"ℹ️ {message}", "#0078d7", duration_ms)

    def show_success(self, message: str, duration_ms: int = 3000):
        """Показывает сообщение об успехе."""
        self._show_message(f"✅ {message}", "#010c01", duration_ms)

    def show_warning(self, message: str, duration_ms: int = 5000):
        """Показывает предупреждение."""
        self._show_message(f"⚠️ {message}", "#d35400", duration_ms)

    def show_error(self, message: str, duration_ms: int = 5000):
        """Показывает ошибку (менее навязчиво, чем MessageBox)."""
        self._show_message(f"❌ {message}", "#d32f2f", duration_ms)

    def _show_message(self, message: str, color: str, duration_ms: int):
        """Внутренний метод показа сообщения."""
        self.message_label.setText(message)
        self.message_label.setStyleSheet(f"color: {color}; font-weight: bold;")

        # Запускаем таймер автоскрытия
        self.clear_timer.start(duration_ms)

    def _clear_message(self):
        """Очищает временное сообщение."""
        self.message_label.clear()
        self.message_label.setStyleSheet("")
