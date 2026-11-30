from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class totaisPorFormaPagto(DataclassModel):
    FORMA_PAGTO: str
    TROCO: float
    TOTAL_PAGTO: float
    DESCONTO: float
    SANGRIA: float
    REFORCO: float 
    TOTAL_FINAL: float
    VALOR_FECHAMENTO: float
    DIFERENCA: float
