from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class emissaoNFCe(DataclassModel):
    NUMERO_PEDIDO: int
    CPF: str

