from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class listaDeCliente(DataclassModel):
    ID_CLIENTE: int
    NOME_CLIENTE: str
    NOME_FANTASIA_CLIENTE: str
    TELEFONE_CLIENTE: str
