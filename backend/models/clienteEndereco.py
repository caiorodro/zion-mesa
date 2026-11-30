from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class clienteEndereco(DataclassModel):
    ID_CLIENTE: int
    ID_ENDERECO: int
