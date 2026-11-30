from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class numeroItemPedido(DataclassModel):
    NUMERO_ITEM: int
