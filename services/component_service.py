# services/component_service.py
import logging
from typing import List, Optional
from models.component import Component
from database.db_manager import DatabaseManager
import sqlite3

# Создаем логгер для этого модуля
logger = logging.getLogger("ElectroSmeta.Services.Component")


class ComponentService:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager

    def get_all_components(self) -> List[Component]:
        """Получает все компоненты из БД и возвращает список объектов Component."""
        components = []
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, name, manufacturer, category, article, internal_id, unit, price, description FROM components"
            )
            rows = cursor.fetchall()
            conn.close()

            for row in rows:
                comp = Component(
                    id=row[0],
                    name=row[1],
                    manufacturer=row[2],
                    category=row[3],
                    article=row[4],
                    internal_id=row[5],
                    unit=row[6],
                    price=row[7],
                    description=row[8],
                )
                components.append(comp)
            logger.debug(f"Загружено {len(components)} компонентов из БД")

        except sqlite3.Error as e:
            print(f"Ошибка при загрузке компонентов: {e}")  # для отладки
            logger.error(f"Ошибка при загрузке компонентов из БД: {e}")
        return components

    # Кнопка Добавить компонент
    def add_component(self, comp: Component) -> Optional[int]:
        """
        Добавляем новый компонент в БД.
        Возвращает id нового компонента или None, если артикул уже существует.
        """
        # 1. Проверяем, существует ли компонент с таким артикулом
        if self._article_exists(comp.article):
            print(
                f"Ошибка: компонент с артикулом '{comp.article}' уже существует."
            )  # для отладки
            logger.warning(f"Попытка добавить дубликат артикула: {comp.article}")
            return None

        # 2. Вставляем новый компонент
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO components 
                (name, manufacturer, category, article, internal_id, unit, price, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    comp.name,
                    comp.manufacturer,
                    comp.category,
                    comp.article,
                    comp.internal_id,
                    comp.unit,
                    comp.price,
                    comp.description,
                ),
            )
            new_id = cursor.lastrowid
            conn.commit()
            conn.close()
            logger.info(f"✅ Компонент добавлен: {comp.name} (ID: {new_id})")
            return new_id

        except sqlite3.Error as e:
            print(f"Ошибка при добавлении компонента: {e}")  # для отладки
            logger.error(f"Ошибка SQL при добавлении компонента: {e}")
            return None

    def get_all_manufacturers(self) -> List[str]:
        """Возвращает отсортированный список уникальных производителей из БД."""
        manufacturers = []
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            # DISTINCT убирает дубли, IS NOT NULL отсекает пустые записи
            cursor.execute("""
                SELECT DISTINCT manufacturer 
                FROM components 
                WHERE manufacturer IS NOT NULL AND manufacturer != '' 
                ORDER BY manufacturer
            """)
            rows = cursor.fetchall()
            conn.close()
            manufacturers = [row[0] for row in rows]
            logger.debug(f"Загружено {len(manufacturers)} уникальных производителей")
        except sqlite3.Error as e:
            logger.error(f"Ошибка при загрузке производителей: {e}")
        return manufacturers

    # Кнопка Редактировать компонент
    def update_component(self, comp: Component) -> bool:
        """Обновляет существующий компонент."""
        if not comp.id:
            logger.error("Попытка обновить компонент без ID")
            return False

        if self._article_exists(comp.article, exclude_id=comp.id):
            logger.warning(f"Артикул '{comp.article}' уже занят другим компонентом")
            return False

        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE components SET
                    name = ?, manufacturer = ?, category = ?, article = ?,
                    internal_id = ?, unit = ?, price = ?, description = ?
                WHERE id = ?
            """,
                (
                    comp.name,
                    comp.manufacturer,
                    comp.category,
                    comp.article,
                    comp.internal_id,
                    comp.unit,
                    comp.price,
                    comp.description,
                    comp.id,
                ),
            )
            conn.commit()
            conn.close()
            logger.info(f"Компонент обновлён: ID {comp.id}")
            return True
        except sqlite3.Error as e:
            logger.error(f"Ошибка SQL при обновлении: {e}")
            return False

    # Кнопка Удалить компонент
    def delete_component(self, component_id: int) -> bool:
        """Удаляет компонент. Связи в сборках удалятся автоматически (CASCADE)."""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM components WHERE id = ?", (component_id,))
            conn.commit()
            conn.close()
            logger.info(f"Компонент удалён: ID {component_id}")
            return True
        except sqlite3.Error as e:
            logger.error(f"Ошибка SQL при удалении: {e}")
            return False

    # Проверка компонента на дублирование
    def _article_exists(self, article: str, exclude_id: int = None) -> bool:
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            if exclude_id:
                cursor.execute(
                    "SELECT 1 FROM components WHERE article = ? AND id != ?",
                    (article, exclude_id),
                )
            else:
                cursor.execute("SELECT 1 FROM components WHERE article = ?", (article,))
            result = cursor.fetchone()
            conn.close()
            return result is not None
        except sqlite3.Error as e:
            logger.error(f"Ошибка проверки артикула: {e}")
            return False

    def get_all_categories(self) -> List[str]:
        """Возвращает отсортированный список уникальных категорий из БД."""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT DISTINCT category 
                FROM components 
                WHERE category IS NOT NULL AND category != '' 
                ORDER BY category
            """)
            rows = cursor.fetchall()
            conn.close()
            return [row[0] for row in rows]
        except sqlite3.Error as e:
            logger.error(f"Ошибка при загрузке категорий: {e}")
            return []