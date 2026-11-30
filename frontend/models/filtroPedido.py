from dataclasses import dataclass
from typing import List

@dataclass
class filtroPedido:
    FILTRO: str
    ORIGEM: str
    STATUS: List[int]