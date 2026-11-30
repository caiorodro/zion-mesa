from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class aberturaCaixa(DataclassModel):
    ID_ABERTURA: int
    DATA_ABERTURA: str
    ID_USUARIO: int
    VALOR_ABERTURA: float
