from dataclasses import dataclass, field
from typing import List, Any

@dataclass
class Page:
    page_no: int
    width: float
    height: float
    blocks: List[Any] = field(default_factory=list)
