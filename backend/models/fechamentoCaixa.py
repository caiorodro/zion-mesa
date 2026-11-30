from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class fechamentoCaixa(DataclassModel):
    ID_ABERTURA: int
    FORMA_PAGTO: str
    VALOR_FECHAMENTO: float
    DATA_FECHAMENTO: str
    DIFERENCA: float 
    ID_FECHAMENTO_LOCAL: int
    ID_TERMINAL: int
