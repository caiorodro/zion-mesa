from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class listaProduto(DataclassModel):
    ID_PRODUTO: int
    DESCRICAO_PRODUTO: str
    PRECO_BALCAO: float
    ID_TRIBUTO: int
    SALDO: float

