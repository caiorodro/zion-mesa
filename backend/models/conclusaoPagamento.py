from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class conclusaoPagamento(DataclassModel):
    NUMERO_PEDIDO: int
    IMPRESSAO: bool
    FISCAL: bool
    NUMERO_IMPRESSORA: int
