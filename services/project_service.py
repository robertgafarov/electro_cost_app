import logging
import sqlite3
from typing import List, Optional
from models.project import Project, ProjectItem
from database.db_manager import DatabaseManager

logger = logging.getLogger("ElectroSmeta.Services.Project")


class ProjectService:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager

    def get_all_projects(self) -> List[Project]:
        """Получить все проекты с составом."""
        projects = []
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, name, description, created_at, updated_at 
                FROM projects ORDER BY updated_at DESC
            """)
            rows = cursor.fetchall()

            for row in rows:
                project = Project(
                    id=row[0],
                    name=row[1],
                    description=row[2],
                    created_at=row[3],
                    updated_at=row[4],
                )
                project.items = self._get_items(cursor, project.id)
                projects.append(project)

            conn.close()
            logger.debug(f"Загружено {len(projects)} проектов")
        except sqlite3.Error as e:
            logger.error(f"Ошибка загрузки проектов: {e}")
        return projects

    def _get_items(self, cursor, project_id: int) -> List[ProjectItem]:
        """Загрузить состав проекта с ДИНАМИЧЕСКИМ расчётом цен."""
        items = []
        try:
            cursor.execute(
                """
                SELECT 
                    pi.id, pi.project_id, pi.assembly_id, pi.component_id, pi.quantity,
                    a.name, a.code,
                    c.name, c.article, c.price, c.unit
                FROM project_items pi
                LEFT JOIN assemblies a ON pi.assembly_id = a.id
                LEFT JOIN components c ON pi.component_id = c.id
                WHERE pi.project_id = ?
                ORDER BY pi.id
            """,
                (project_id,),
            )

            for row in cursor.fetchall():
                assembly_id = row[2]

                if assembly_id:
                    # ✅ Динамический расчёт: всегда актуальная цена из каталога
                    unit_price = self._calculate_assembly_cost(cursor, assembly_id)
                else:
                    unit_price = row[9] or 0.0  # Цена компонента из БД

                item = ProjectItem(
                    id=row[0],
                    project_id=row[1],
                    assembly_id=assembly_id,
                    component_id=row[3],
                    quantity=row[4],
                    assembly_name=row[5],
                    assembly_code=row[6],
                    component_name=row[7],
                    component_article=row[8],
                    unit_price=unit_price,
                )
                items.append(item)
        except sqlite3.Error as e:
            logger.error(f"Ошибка загрузки состава проекта: {e}")
        return items

    def _calculate_assembly_cost(self, cursor, assembly_id: int) -> float:
        """Рассчитать стоимость сборки по её составу."""
        try:
            cursor.execute(
                """
                SELECT SUM(c.price * ai.quantity)
                FROM assembly_items ai
                JOIN components c ON ai.component_id = c.id
                WHERE ai.assembly_id = ?
            """,
                (assembly_id,),
            )
            result = cursor.fetchone()[0]
            return float(result) if result else 0.0
        except sqlite3.Error:
            return 0.0

    def add_project(self, project: Project) -> Optional[int]:
        """Создать новый проект."""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO projects (name, description) VALUES (?, ?)",
                (project.name, project.description),
            )
            new_id = cursor.lastrowid
            conn.commit()
            conn.close()
            logger.info(f"✅ Проект создан: {project.name} (ID: {new_id})")
            return new_id
        except sqlite3.Error as e:
            logger.error(f"Ошибка создания проекта: {e}")
            return None

    def delete_project(self, project_id: int) -> bool:
        """Удалить проект (состав удалится каскадно)."""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM projects WHERE id = ?", (project_id,))
            conn.commit()
            conn.close()
            logger.info(f"Проект удалён: ID {project_id}")
            return True
        except sqlite3.Error as e:
            logger.error(f"Ошибка удаления проекта: {e}")
            return False

    def save_project_items(self, project_id: int, items: List[ProjectItem]) -> bool:
        """Сохранить состав проекта (полная замена)."""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()

            # Удаляем старый состав
            cursor.execute(
                "DELETE FROM project_items WHERE project_id = ?", (project_id,)
            )

            # Вставляем новый
            for item in items:
                cursor.execute(
                    """
                    INSERT INTO project_items (project_id, assembly_id, component_id, quantity)
                    VALUES (?, ?, ?, ?)
                """,
                    (project_id, item.assembly_id, item.component_id, item.quantity),
                )

            conn.commit()
            conn.close()
            logger.info(f"Состав проекта {project_id} сохранён: {len(items)} позиций")
            return True
        except sqlite3.Error as e:
            logger.error(f"Ошибка сохранения состава проекта: {e}")
            return False

    def update_project(self, project: Project) -> bool:
        """Обновляет название и описание проекта."""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE projects SET name=?, description=?, updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            """,
                (project.name, project.description, project.id),
            )
            conn.commit()
            conn.close()
            return True
        except sqlite3.Error as e:
            logger.error(f"Ошибка обновления проекта: {e}")
            return False
