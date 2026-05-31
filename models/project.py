from dataclasses import dataclass, field
from typing import Optional, List
import math


@dataclass
class ProjectItem:
    """Позиция в проекте (сборка или компонент)."""

    id: Optional[int] = None
    project_id: int = 0
    assembly_id: Optional[int] = None
    component_id: Optional[int] = None
    quantity: float = 1.0

    # Заполняются при загрузке
    assembly_name: Optional[str] = None
    assembly_code: Optional[str] = None
    component_name: Optional[str] = None
    component_article: Optional[str] = None
    unit_price: float = 0.0  # Цена за единицу (сборки или компонента)

    @property
    def is_assembly(self) -> bool:
        return self.assembly_id is not None

    @property
    def display_name(self) -> str:
        if self.is_assembly:
            return f"[{self.assembly_code}] {self.assembly_name}"
        return self.component_name or "Неизвестный компонент"

    @property
    def total_price(self) -> float:
        return self.unit_price * self.quantity


@dataclass
class Project:
    """Проект (смета)."""

    name: str
    id: Optional[int] = None
    description: Optional[str] = None
    items: List[ProjectItem] = field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @property
    def total_cost(self) -> int:
        """Итоговая стоимость (округление вверх)."""
        total = sum(item.total_price for item in self.items)
        return math.ceil(total)

    @property
    def items_count(self) -> int:
        return len(self.items)
