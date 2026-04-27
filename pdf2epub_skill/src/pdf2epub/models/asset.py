from dataclasses import dataclass

@dataclass
class Asset:
    asset_id: str
    path: str
    media_type: str
