from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class listaDeTributo(DataclassModel):
    ID_TRIBUTO: int
    NOME_OPERACAO: str
