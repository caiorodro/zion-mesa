from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class listaDeCaixa(DataclassModel):
    ID_ABERTURA: int
    DATA_ABERTURA: str
    VALOR_ABERTURA: float
    VALOR_FECHAMENTO: float
    USUARIO: str
    DATA_FECHAMENTO: str

