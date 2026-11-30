from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class Cliente_Endereco_Transporte(DataclassModel):
    ID_CLIENTE: int
    NOME_CLIENTE: str
    ID_ENDERECO: int
    ENDERECO: str
    ID_TRANSPORTE: int
    NOME_TRANSPORTE: str
