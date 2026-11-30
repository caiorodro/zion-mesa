from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class pedidoCliente(DataclassModel):
    NUMERO_PEDIDO: int
    NOME_CLIENTE: str
