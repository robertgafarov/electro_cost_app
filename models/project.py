from dataclasses import dataclass
from typing import Optional, List


@dataclass
class Project:
    id: Optional[int]
    name: str
    description: Optional[str] = None
    items: List = None
