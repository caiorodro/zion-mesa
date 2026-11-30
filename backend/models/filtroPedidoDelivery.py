from __future__ import annotations
from typing import List
from dataclasses import dataclass
from models.dataclassModel import DataclassModel

@dataclass
class filtroPedidoDelivery(DataclassModel):
    FILTRO: str
    ORIGEM: str
    STATUS: List[int]
    PERIODO_INICIAL: str
    PERIODO_FINAL: str
