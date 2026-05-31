import sys
import sqlite3
import logging
from pathlib import Path

logger = logging.getLogger("ElectroSmeta.Database")

def get_resource_path(relative_path: str) -> Path:
    """
    Возвращает абсолютный путь к ресурсу.
    Работает и при запуске из исходников, и из .exe (PyInstaller).
    """
    if getattr(sys, 'frozen', False):
        # Запуск из скомпилированного exe
        base_path = Path(sys._MEIPASS)
    else:
        # Запуск из исходных кодов (обычный python main.py)
        base_path = Path(__file__).parent.parent  # Корень проекта
    
    return base_path / relative_path

class DatabaseManager:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.schema_path = get_resource_path("database/schema.sql")
        
        logger.info(f"📂 Путь к БД: {self.db_path}")
        logger.info(f"📜 Путь к схеме: {self.schema_path}")
        
        self.init_db()

    def init_db(self):
        """Создает таблицы, если их нет."""
        if not self.schema_path.exists():
            logger.error(f"❌ Файл схемы не найден: {self.schema_path}")
            raise FileNotFoundError(f"Schema file not found: {self.schema_path}")

        with open(self.schema_path, 'r', encoding='utf-8') as f:
            schema_sql = f.read()

        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.executescript(schema_sql)
            conn.commit()
            logger.info("✅ База данных успешно инициализирована")
        except sqlite3.Error as e:
            logger.error(f"❌ Ошибка инициализации БД: {e}")
            raise
        finally:
            conn.close()

    def get_connection(self) -> sqlite3.Connection:
        """Возвращает соединение с БД."""
        conn = sqlite3.connect(str(self.db_path))
        conn.execute("PRAGMA foreign_keys = ON")
        return conn