from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel

@dataclass
class novaMesa(DataclassModel):
    MESA: int
    NOME_MESA: str
    NUMERO_PEDIDO: int
