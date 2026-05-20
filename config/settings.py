from pathlib import Path

# Папка для хранения данных приложения
APP_DATA_DIR = Path.home() / "Documents" / "ElectroCost"
APP_DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_NAME = "equipment.db"
DEFAULT_DB_PATH = APP_DATA_DIR / DATABASE_NAME


def get_database_path():
    return str(DEFAULT_DB_PATH)
