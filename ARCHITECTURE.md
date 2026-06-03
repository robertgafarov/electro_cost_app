# Архитектура проекта ElectroSmeta

## 🎯 Назначение

Десктопное приложение для расчёта стоимости электрооборудования:
каталог компонентов → конструктор сборок → проекты (сметы) → экспорт в Excel.

## 📁 Структура и назначение файлов

### Точки входа

- `main.py` — инициализация QApplication, загрузка настроек, темы, БД
- `build.spec` — конфигурация PyInstaller для сборки .exe

### Конфигурация (`config/`)

- `settings.py` — константы (`APP_DATA_DIR`, `DEFAULT_DB_PATH`) + dataclass `AppSettings`
- Настройки хранятся в `C:\Users\<user>\Documents\ElectroCost\settings.json`

### База данных (`database/`)

- `db_manager.py` — класс `DatabaseManager`, инициализация схемы через `schema.sql`
- `schema.sql` — таблицы: components, assemblies, assembly_items, projects, project_items
- Поддержка `sys.frozen` для работы из .exe

### Модели (`models/`)

- `component.py` — компонент (артикул, цена, категория, производитель)
- `assembly.py` — сборка (код, название) + AssemblyItem (связь с компонентами)
- `project.py` — проект (смета) + ProjectItem (сборка или компонент с количеством)
- `settings_model.py` — АДАПТЕР к `utils.settings_manager.SettingsManager` (старый интерфейс)

### Сервисы (`services/`)

- `component_service.py` — CRUD компонентов
- `assembly_service.py` — CRUD сборок + `clear_assembly_items`, `add_assembly_item`
- `project_service.py` — CRUD проектов + `_calculate_assembly_cost` (динамический расчёт)

### UI (`ui/`)

- `main_window.py` — главное окно, вкладки (Проекты/Сборки/Компоненты),
  кнопка ⚙️ настроек, `StatusBarManager`, `_on_tab_changed`, `_open_settings`, `_on_settings_changed`
- `components_view.py` — таблица компонентов (Добавить/Редактировать/Удалить/Импорт)
- `assemblies_view.py` — таблица сборок + импорт/экспорт Excel
  - метод `set_components_view` — прямое обновление каталога после импорта
  - метод `_show_assembly_contents` — показывает состав в QDialog с QTableView
- `projects_view.py` — таблица проектов + экспорт сметы
- `dialogs/` — все диалоги (project_dialog.py, assembly_dialog.py,
  component_dialog.py, component_selector_dialog.py, new_components_dialog.py, settings_dialog.py)
- `models/` — Qt-модели для QTableView (component_table_model.py,
  assembly_table_model.py, project_table_model.py)

### Утилиты (`utils/`)

- `settings_manager.py` — класс `SettingsManager`, работает с `settings.json`
- `status_bar_manager.py` — менеджер статус-бара (контекст слева + сообщения в центре)
  - методы: `update_context`, `show_success`, `show_info`, `show_warning`, `show_error`
- `app_launcher.py` — функция `restart_application()` для перезапуска при смене БД
- `assembly_exporter.py` — экспорт сборки в Excel (openpyxl)
- `assembly_importer.py` — импорт сборки из Excel + `parse_assembly_metadata`
- `project_exporter.py` — экспорт сметы проекта в Excel
- `excel_exporter.py`, `excel_importer.py` — общие утилиты для Excel
- `backup_manager.py` — резервное копирование БД

### Ресурсы (`resources/`)

- `themes/light.qss` — светлая тема
- `themes/dark.qss` — тёмная тема
- `import_template.xlsx` — шаблон для импорта

## 🎯 Реализованные фичи

1. ✅ Каталог компонентов с фильтрами и поиском
2. ✅ Конструктор сборок с импортом/экспортом Excel
3. ✅ Авто-создание недостающих компонентов при импорте
4. ✅ Проекты (сметы) из сборок + компонентов
5. ✅ Динамический расчёт стоимости (изменили цену в каталоге → проекты пересчитались)
6. ✅ Просмотр состава сборки в диалоге (QTableView)
7. ✅ Экспорт сметы в Excel
8. ✅ Окно настроек с переключателем темы (light/dark)
9. ✅ Выбор пути к локальной БД (с перезапуском приложения)
10. ✅ Менеджер статус-бара с контекстом и уведомлениями
11. ✅ Бэкап/восстановление БД
12. ✅ Сборка в .exe через PyInstaller (console=False)

## 📝 Принятые архитектурные решения

- **Нет облачной БД**: SQLite + облачные диски (Яндекс/Google/Dropbox) небезопасны
  из-за файлов блокировок и конфликтов версий. Отложено в бэклог.
- **Статус-бар вместо QMessageBox** для некритичных уведомлений (менее навязчиво).
- **Прямая передача ссылок между view** (`set_components_view`, `set_assemblies_view`)
  вместо сигналов — надёжнее и проще отлаживать.
- **Динамический расчёт цен** в проектах — `_calculate_assembly_cost` вызывается
  при каждой загрузке, а не кэшируется.
- **SettingsModel как адаптер** — для обратной совместимости с существующим settings_dialog.py.

## 🔮 Бэклог (на будущее)

- [ ] Дашборд со статистикой на главной вкладке
- [ ] Экспорт сметы в PDF с логотипом компании
- [ ] История изменений проектов
- [ ] Глобальный поиск по всем вкладкам
- [ ] Облачная БД (правильная архитектура: HTTP-API или централизованный сервер)
- [ ] Печать смет
- [ ] Мультипользовательский режим

## 🐛 Известные особенности

- `main_window.py`: порядок инициализации важен — `status_manager` должен быть
  создан ПЕРЕД вызовом `set_status_manager` во view.
- При импорте сборки окно выбора файла не должно открываться дважды — следить,
  чтобы метод `on_import_clicked` не дублировался в файле.
- `QStandardItemModel` импортируется из `PyQt6.QtGui`, а не из `QtWidgets`.
