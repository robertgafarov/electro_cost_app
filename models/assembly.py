from dataclasses import dataclass, field
from typing import Optional, List
from models.component import Component

@dataclass
class AssemblyItem:
    """Элемент состава сборки."""
    id: Optional[int]
    assembly_id: int
    component_id: int
    quantity: float
    component: Optional[Component] = None  # Заполняется при загрузке

@dataclass
class Assembly:
    """Сборка (типовое решение)."""
    # Обязательные
    code: str
    name: str
    
    # Опциональные
    id: Optional[int] = None
    description: Optional[str] = None
    items: List[AssemblyItem] = field(default_factory=list)
    
    @property
    def total_cost(self) -> int:
        """Суммарная стоимость (округление вверх)."""
        import math
        total = sum(
            (item.component.price * item.quantity)
            for item in self.items
            if item.component
        )
        return math.ceil(total)
    
    @property
    def items_count(self) -> int:
        """Количество позиций в сборке."""
        return len(self.items)