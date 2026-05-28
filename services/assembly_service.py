import logging
import sqlite3
import math
from typing import List, Optional
from models.assembly import Assembly, AssemblyItem
from models.component import Component
from database.db_manager import DatabaseManager

logger = logging.getLogger("ElectroSmeta.Services.Assembly")


class AssemblyService:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager

    def get_all_assemblies(self) -> List[Assembly]:
        """Получить все сборки с их составом."""
        assemblies = []
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, code, name, description FROM assemblies ORDER BY code")
            rows = cursor.fetchall()

            for row in rows:
                assembly = Assembly(
                    id=row[0], code=row[1], name=row[2], description=row[3]
                )
                assembly.items = self._get_items(cursor, assembly.id)
                assemblies.append(assembly)

            conn.close()
            logger.debug(f"Загружено {len(assemblies)} сборок")
        except sqlite3.Error as e:
            logger.error(f"Ошибка загрузки сборок: {e}")
        return assemblies

    def _get_items(self, cursor, assembly_id: int) -> List[AssemblyItem]:
        """Загрузить состав сборки с данными компонентов."""
        items = []
        try:
            cursor.execute("""
                SELECT 
                    ai.id, ai.assembly_id, ai.component_id, ai.quantity,
                    c.id, c.name, c.manufacturer, c.category, c.article,
                    c.internal_id, c.unit, c.price, c.description
                FROM assembly_items ai
                JOIN components c ON ai.component_id = c.id
                WHERE ai.assembly_id = ?
                ORDER BY c.name
            """, (assembly_id,))
            
            for row in cursor.fetchall():
                comp = Component(
                    id=row[4], name=row[5], manufacturer=row[6],
                    category=row[7], article=row[8], internal_id=row[9],
                    unit=row[10], price=row[11], description=row[12]
                )
                item = AssemblyItem(
                    id=row[0], assembly_id=row[1],
                    component_id=row[2], quantity=row[3],
                    component=comp
                )
                items.append(item)
        except sqlite3.Error as e:
            logger.error(f"Ошибка загрузки состава сборки: {e}")
        return items

    def add_assembly(self, assembly: Assembly) -> Optional[int]:
        """Создать новую сборку."""
        if self._code_exists(assembly.code):
            logger.warning(f"Код '{assembly.code}' уже используется")
            return None

        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO assemblies (code, name, description)
                VALUES (?, ?, ?)
            """, (assembly.code, assembly.name, assembly.description))
            new_id = cursor.lastrowid
            conn.commit()
            conn.close()
            logger.info(f"✅ Сборка создана: {assembly.code} (ID: {new_id})")
            return new_id
        except sqlite3.Error as e:
            logger.error(f"Ошибка создания сборки: {e}")
            return None

    def delete_assembly(self, assembly_id: int) -> bool:
        """Удалить сборку (состав удалится каскадно)."""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM assemblies WHERE id = ?", (assembly_id,))
            conn.commit()
            conn.close()
            logger.info(f"Сборка удалена: ID {assembly_id}")
            return True
        except sqlite3.Error as e:
            logger.error(f"Ошибка удаления сборки: {e}")
            return False

    def _code_exists(self, code: str, exclude_id: int = None) -> bool:
        """Проверка уникальности кода сборки."""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            if exclude_id:
                cursor.execute("SELECT 1 FROM assemblies WHERE code = ? AND id != ?", (code, exclude_id))
            else:
                cursor.execute("SELECT 1 FROM assemblies WHERE code = ?", (code,))
            result = cursor.fetchone()
            conn.close()
            return result is not None
        except sqlite3.Error as e:
            logger.error(f"Ошибка проверки кода: {e}")
            return False
    def update_assembly(self, assembly: Assembly) -> bool:
        """Обновляет шапку сборки."""
        if self._code_exists(assembly.code, exclude_id=assembly.id):
            return False
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE assemblies SET code=?, name=?, description=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """, (assembly.code, assembly.name, assembly.description, assembly.id))
            conn.commit()
            conn.close()
            return True
        except sqlite3.Error as e:
            logger.error(f"Ошибка обновления сборки: {e}")
            return False

    def clear_assembly_items(self, assembly_id: int) -> None:
        """Удаляет весь состав сборки."""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM assembly_items WHERE assembly_id=?", (assembly_id,))
            conn.commit()
            conn.close()
        except sqlite3.Error as e:
            logger.error(f"Ошибка очистки состава: {e}")

    def add_assembly_item(self, assembly_id: int, component_id: int, quantity: float) -> bool:
        """Добавляет компонент в сборку (или обновляет количество)."""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO assembly_items (assembly_id, component_id, quantity)
                VALUES (?, ?, ?)
                ON CONFLICT(assembly_id, component_id) DO UPDATE SET quantity=excluded.quantity
            """, (assembly_id, component_id, quantity))
            conn.commit()
            conn.close()
            return True
        except sqlite3.Error as e:
            logger.error(f"Ошибка добавления позиции: {e}")
            return False

    def get_all_components_for_selection(self) -> List[Component]:
        """Получает все компоненты для диалога выбора."""
        return self.db_manager.get_connection().cursor().execute(
            "SELECT id, name, manufacturer, category, article, internal_id, unit, price, description FROM components ORDER BY name"
        ).fetchall()            