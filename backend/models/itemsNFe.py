from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class itemsNFe(DataclassModel):
    NUMERO_ITEM: int
    DESCRICAO_PRODUTO: str
    QTDE: int
    PRECO: float
    TOTAL: float
    ID_TRIBUTO: int
