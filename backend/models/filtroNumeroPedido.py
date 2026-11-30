from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class filtroNumeroPedido(DataclassModel):
    NUMERO_PEDIDO: int
