import json
import logging
from pathlib import Path
from typing import Optional
from config.settings import AppSettings

logger = logging.getLogger("ElectroSmeta.Utils.Settings")


class SettingsManager:
    """Менеджер настроек приложения. Хранит settings.json рядом с БД."""

    def __init__(self, settings_dir: Path):
        self.settings_dir = settings_dir
        self.settings_file = settings_dir / "settings.json"
        self.settings: AppSettings = AppSettings()

    def load(self) -> AppSettings:
        """Загружает настройки из файла. При отсутствии — значения по умолчанию."""
        try:
            if self.settings_file.exists():
                with open(self.settings_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.settings = AppSettings.from_dict(data)
                logger.info(f"✅ Настройки загружены из {self.settings_file}")
            else:
                logger.info(
                    "📝 Файл настроек не найден, используются значения по умолчанию"
                )
                self.settings = AppSettings()
                self.save()  # Создаём файл сразу
        except Exception as e:
            logger.error(
                f"❌ Ошибка загрузки настроек: {e}. Используются значения по умолчанию."
            )
            self.settings = AppSettings()

        return self.settings

    def save(self) -> bool:
        """Сохраняет текущие настройки в файл."""
        try:
            self.settings_dir.mkdir(parents=True, exist_ok=True)
            with open(self.settings_file, "w", encoding="utf-8") as f:
                json.dump(self.settings.to_dict(), f, indent=2, ensure_ascii=False)
            logger.info(f"💾 Настройки сохранены в {self.settings_file}")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения настроек: {e}")
            return False

    def update(self, **kwargs) -> bool:
        """Обновляет указанные поля и сохраняет."""
        for key, value in kwargs.items():
            if hasattr(self.settings, key):
                setattr(self.settings, key, value)
            else:
                logger.warning(f"⚠️ Неизвестное поле настройки: {key}")
        return self.save()

    def get(self) -> AppSettings:
        """Возвращает текущие настройки."""
        return self.settings
