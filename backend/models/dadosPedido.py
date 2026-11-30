from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class dadosPedido(DataclassModel):
    NUMERO_PEDIDO: int
    ID_CLIENTE: int
    ID_ENDERECO: int
    ID_TRANSPORTE: int
    TAXA_ENTREGA: float
    ADICIONAL: float
    DESCONTO: float
    INFO_ADICIONAL: str
    TOTAL_PRODUTOS: float
    TIPO_ADICIONAL: str

