from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class IMPRESSAO_PEDIDO(DataclassModel):
    IMPRESSAO_NAO_FISCAL: int 
    IMPRESSAO_FISCAL: int
    NUMERO_IMPRESSORA: int
    NUMERO_VIAS: int

