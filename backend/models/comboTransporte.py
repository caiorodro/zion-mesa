from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class comboTransporte(DataclassModel):
    ID_TRANSPORTE: int
    NOME_TRANSPORTE: str
