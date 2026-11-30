from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class dadosClienteEndereco(DataclassModel):
    cliente: dadosCliente
    endereco: dadosEndereco

