import shutil
from datetime import datetime
from pathlib import Path
from config.settings import DEFAULT_DB_PATH


def create_backup():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = Path(DEFAULT_DB_PATH).parent / "backup"
    backup_dir.mkdir(exist_ok=True)
    backup_path = backup_dir / f"equipment_{timestamp}.bak"
    shutil.copy2(DEFAULT_DB_PATH, backup_path)
    return backup_path
