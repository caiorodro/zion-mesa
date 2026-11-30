from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class TOTAL_PEDIDO(DataclassModel):
    TOTAL_PRODUTOS: float
    VALOR_ADICIONAL: float
    VALOR_DESCONTO: float
    TAXA_ENTREGA: float
    TOTAL_PEDIDO: float
    TIPO_ADICIONAL: str
