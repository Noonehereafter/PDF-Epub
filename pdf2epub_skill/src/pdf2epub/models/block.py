from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Any

@dataclass
class Block:
    id: str
    page_no: int
    bbox: Tuple[float, float, float, float]
    block_type: str
    lines: List[Any] = field(default_factory=list)
    reading_order: Optional[int] = None
    text: str = ""
