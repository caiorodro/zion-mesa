from __future__ import annotations
from typing import List
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
from models.editPedido import editItemPedido, editPedidoPagamento

@dataclass
class pedidoZe(DataclassModel):
    NUMERO_PEDIDO: int
    ID_CLIENTE: int
    NOME_CLIENTE: str
    ID_ENDERECO: int
    ENDERECO: str
    NUMERO_ENDERECO: str
    COMPLEMENTO: str
    BAIRRO: str
    CEP: str
    CIDADE: str
    UF: str
    ID_TRANSPORTE: int
    NOME_TRANSPORTE: str
    ORIGEM: str
    TAXA_ENTREGA: float
    VALOR_ADICIONAL: float
    VALOR_DESCONTO: float
    INFO_ADICIONAL: str
    ID_CAIXA: int
    ITEMS: List[editItemPedido]
    PAGAMENTOS: List[editPedidoPagamento]

