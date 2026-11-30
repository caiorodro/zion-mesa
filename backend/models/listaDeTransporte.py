from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class listaDeTransporte(DataclassModel):
    ID_TRANSPORTE: int
    NOME_TRANSPORTE: str

