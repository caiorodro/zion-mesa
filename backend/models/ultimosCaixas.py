from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class ultimosCaixas(DataclassModel):
    ID_ABERTURA: int
    DATA_ABERTURA: str
