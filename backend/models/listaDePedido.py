from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class listaDePedido(DataclassModel):
    NUMERO_PEDIDO: int
    NUMERO_PEDIDO_IFOOD: str
    NUMERO_PEDIDO_ZE: int
    DATA_HORA: str
    NOME_CLIENTE: str
    ORIGEM: str
    STATUS_PEDIDO: str
    NOME_CLIENTE: str
    TRANSPORTE: str
    TOTAL_PEDIDO: float
    TAXA_ENTREGA: float
    PAGAMENTOS: str
    ENDERECO: str
    TELEFONE: str
    ITEMS: str
    ID_CAIXA: int
