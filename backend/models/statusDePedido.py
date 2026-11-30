from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class statusDePedido(DataclassModel):
    ID_STATUS: int
    DESCRICAO: str
