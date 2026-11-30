from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class produtoQtde(DataclassModel):
    DESCRICAO_PRODUTO: str
    QTDE: int
