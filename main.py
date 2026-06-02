import sys
import logging
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont

from config.settings import get_database_path, APP_DATA_DIR
from database.db_manager import DatabaseManager
from ui.main_window import MainWindow

from services.component_service import ComponentService  # ← не забудьте импорт!
from models.component import Component  # ← ЭТОТ ИМПОРТ ОБЯЗАТЕЛЕН ДЛЯ ТЕСТА
from pathlib import Path

qss_path = Path(__file__).parent / "resources" / "style.qss"

# === НАСТРОЙКА ЛОГГИРОВАНИЯ ===
LOG_FILE = APP_DATA_DIR / "electro_smeta.log"

logging.basicConfig(
    level=logging.INFO,  # Уровень детализации (DEBUG, INFO, WARNING, ERROR)
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),  # Запись в файл
        logging.StreamHandler(sys.stdout),  # Вывод в консоль
    ],
)
logger = logging.getLogger("ElectroSmeta.Main")
# ==============================

def get_resource_path(relative_path: str) -> Path:
    """Работает и из исходников, и из exe."""
    if getattr(sys, 'frozen', False):
        return Path(sys._MEIPASS) / relative_path
    else:
        return Path(__file__).parent / relative_path


def main():
    logger.info("🚀 Запуск приложения ЭлектроСмета")

    # === НОВОЕ: Загрузка настроек ===
    from utils.settings_manager import SettingsManager
    settings_manager = SettingsManager(APP_DATA_DIR)
    settings = settings_manager.load()

    try:
        app = QApplication(sys.argv)
        app.setProperty("settings_manager", settings_manager)
        qss_path = get_resource_path("style.qss")
        app.setApplicationName("Калькулятор Смета")

        if qss_path.exists():
            with open(qss_path, "r", encoding="utf-8") as f:
                app.setStyleSheet(f.read())
            print(f"✅ Стили загружены: {qss_path}")
        else:
            print(f"⚠️ Файл стилей не найден: {qss_path}")    

        db_path = get_database_path()

        # Логирование пути к БД (исправленная версия)
        import os

        logger.info(f"📂 Путь к базе данных: {db_path}")
        logger.info(
            f"📂 Файл существует: {os.path.exists(db_path)}"
        )  # ← Используем os.path

        db_manager = DatabaseManager(db_path)
        db_manager.init_db()

        # В main.py, после создания db_manager:
        service = ComponentService(db_manager)
        comps = service.get_all_components()
        print("Загружено компонентов:", len(comps))
        for c in comps:
            print(f"- {c.name} ({c.article}) — {c.price} руб.")
        # ----------------------------------------------------

        # --- ТЕСТ ДОБАВЛЕНИЯ (удалите позже) ---
        # new_comp = Component(
        #     id=None,
        #     name="Автомат 6А, 1Р",
        #     manufacturer="Schneider",
        #     article="А9К24106",
        #     internal_id=None,
        #     unit="шт",
        #     price=250.0,
        #     description="Однополюсный автоматический выключатель"
        # )
        # comp_id = service.add_component(new_comp)
        # if comp_id:
        #     print(f"✅ Компонент добавлен с ID: {comp_id}")
        # else:
        #     print("❌ Не удалось добавить компонент")

        # Перезагрузим список
        comps = service.get_all_components()
        print("Теперь компонентов:", len(comps))
        # -------------------------------------------------

        window = MainWindow(db_manager)
        window.show()

        sys.exit(app.exec())

    except Exception as e:
        # Если приложение упадет с фатальной ошибкой, мы запишем её в лог
        logger.critical(f"💥 Критическая ошибка запуска: {e}", exc_info=True)


if __name__ == "__main__":
    main()
