from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class dadosFechamento(DataclassModel):
    ID_FECHAMENTO: int
    FORMA_PAGTO: str
    DATA_FECHAMENTO: str
    VALOR_FECHAMENTO: float
    DIFERENCA: float

