from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class pedidoCaixa(DataclassModel):
    NUMERO_PEDIDO: int
    ID_CAIXA: int
