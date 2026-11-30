from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class resumoFechamento(DataclassModel):
    USUARIO: str
    PERIODO_INICIAL: str
    PERIODO_FINAL: str
    FORMA_PAGTO: str
    ABERTURA: float
    TOTAL: float
    DESCONTO: float
    SANGRIA: float
    REFORCO: float
    TOTAL_GERAL: float
    DIFERENCA: float
    DATA_FECHAMENTO: str
    VALOR_FECHAMENTO: float
