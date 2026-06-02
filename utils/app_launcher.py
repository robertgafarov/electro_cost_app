# utils/app_launcher.py

import sys
import os
import subprocess
from pathlib import Path


def restart_application():
    """Перезапускает приложение с теми же аргументами."""
    python = sys.executable

    # Если запущено из exe
    if getattr(sys, "frozen", False):
        exe_path = sys.executable
        subprocess.Popen([exe_path] + sys.argv[1:])
    else:
        # Запуск из исходников
        script = os.path.abspath(sys.argv[0])
        subprocess.Popen([python, script] + sys.argv[1:])

    # Завершаем текущий процесс
    sys.exit(0)
