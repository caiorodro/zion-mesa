from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class listaDePagamentos(DataclassModel):
    NUMERO_PEDIDO: int
    DATA_HORA: str
    STATUS_PEDIDO: str
    CLIENTE: str
    TOTAL_PEDIDO: float
    TOTAL_PAGO: float
    CODIGO_NSU: str
    ID_PAGAMENTO: int
    VALOR_PAGO_STONE: float
