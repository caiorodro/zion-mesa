from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class filtroEndereco(DataclassModel):
    ID_CLIENTE: int
    FILTRO: str
