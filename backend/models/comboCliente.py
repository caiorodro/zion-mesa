from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class comboCliente(DataclassModel):
    ID_CLIENTE: int
    NOME_CLIENTE: str
    CPF: str
    TELEFONE_CLIENTE: str
