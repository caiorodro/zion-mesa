from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class listaFormaPagto(DataclassModel):
    ID_FORMA: int
    DESCRICAO_FORMA: str
