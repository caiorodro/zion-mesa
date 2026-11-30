from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class listaDeUsuario(DataclassModel):
    ID_USUARIO: int
    NOME_USUARIO: str

