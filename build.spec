# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('database/schema.sql', 'database'),  # Копируем схему БД
        ('style.qss', '.'),
        ('resources/themes', 'resources/themes'), 
    ],
    hiddenimports=['PyQt6.QtGui', 'PyQt6.QtWidgets', 'openpyxl'],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='ProjectApp',           # Имя exe-файла
    debug=False,
    strip=False,
    upx=True,                       # Сжатие (уменьшает размер)
    console=False,                  # ← БЕЗ консоли (для GUI-приложения)
    icon=None,                      # Можно указать путь к .ico файлу
)