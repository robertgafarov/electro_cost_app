# models/settings_model.py

from utils.settings_manager import SettingsManager
from config.settings import APP_DATA_DIR


class SettingsModel:
    """Адаптер для совместимости с SettingsDialog.
    Использует новый SettingsManager под капотом."""
    
    def __init__(self):
        self._manager = SettingsManager(APP_DATA_DIR)
        self._manager.load()
    
    def get_theme(self):
        return self._manager.get().theme
    
    def set_theme(self, theme: str):
        self._manager.update(theme=theme)
    
    def get_db_path(self):
        path = self._manager.get().local_db_path
        return path if path else str(APP_DATA_DIR / "equipment.db")
    
    def set_db_path(self, path: str):
        self._manager.update(local_db_path=path)