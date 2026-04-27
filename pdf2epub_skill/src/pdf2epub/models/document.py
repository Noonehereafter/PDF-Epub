from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

@dataclass
class Document:
    doc_id: str = ""
    pages: List[Any] = field(default_factory=list)
    meta: Dict[str, Any] = field(default_factory=dict)
