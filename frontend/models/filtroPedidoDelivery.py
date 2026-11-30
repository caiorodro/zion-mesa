from dataclasses import dataclass
from typing import List

@dataclass
class filtroPedidoDelivery:
    FILTRO: str
    ORIGEM: str
    STATUS: List[int]
    PERIODO_INICIAL: str
    PERIODO_FINAL: str