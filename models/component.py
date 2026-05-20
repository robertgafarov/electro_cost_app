# определение компонента

from dataclasses import dataclass
from typing import Optional


@dataclass
class Component:
    
    
    name: str  # название компонента
    article: str  # артикул
    unit: str  # единица измерения
    price: float  # цена

    id: Optional[int] = None  # id добавленного компонента
    manufacturer: Optional[str] = None  # производитель
    category: Optional[str] = None # категория компонента
    internal_id: Optional[str] = None  # внутренний id
    description: Optional[str] = None  # описание
