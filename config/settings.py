from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional
import json

# Папка для хранения данных приложения
APP_DATA_DIR = Path.home() / "Documents" / "ElectroCost"
APP_DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_NAME = "equipment.db"
DEFAULT_DB_PATH = APP_DATA_DIR / DATABASE_NAME


def get_database_path():
    return str(DEFAULT_DB_PATH)

@dataclass
class AppSettings:
    """Настройки приложения."""
    
    # Тема интерфейса
    theme: str = "light"                    # light | dark
    
    # Источник базы данных
    db_source: str = "local"                # local | cloud
    local_db_path: str = ""                 # Путь к локальной БД (пусто = по умолчанию)
    cloud_db_url: str = ""                  # URL облачной БД
    cloud_auth_token: str = ""              # Токен доступа
    
    # Общие настройки
    auto_backup: bool = True
    language: str = "ru"
    last_project_id: Optional[int] = None   # Последний открытый проект
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> "AppSettings":
        """Создаёт объект из словаря, игнорируя неизвестные поля."""
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)