import sqlite3
import os
from pathlib import Path


class DatabaseManager:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def init_database(self):
        """Создаёт файл БД и таблицы при первом запуске."""
        os.makedirs(Path(self.db_path).parent, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            with open(Path(__file__).parent / "schema.sql", "r", encoding="utf-8") as f:
                conn.executescript(f.read())

    def get_connection(self):
        """Возвращает новое соединение с БД."""
        return sqlite3.connect(self.db_path, check_same_thread=False)
