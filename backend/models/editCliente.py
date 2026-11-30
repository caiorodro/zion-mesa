from __future__ import annotations
from typing import List
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
from models.dadosCliente import dadosCliente
from models.dadosEndereco import dadosEndereco

@dataclass
class editCliente(DataclassModel):
    cliente: dadosCliente
    endereco: List[dadosEndereco]

