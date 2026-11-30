from __future__ import annotations
from typing import List
from dataclasses import dataclass
from models.dataclassModel import DataclassModel

@dataclass
class editItemPedido(DataclassModel):
    NUMERO_ITEM: int
    NUMERO_PEDIDO: int
    ID_PRODUTO: int
    ID_TRIBUTO: int
    DESCRICAO_PRODUTO: str
    QTDE: int
    PRECO: float
    TOTAL: float
    # dd/mm/aaaa hh:mm do lançamento (tb_atendimento_comanda.DATA_HORA); '' se não houver
    DATA_HORA: str = ''

@dataclass
class editPedidoPagamento(DataclassModel):
    ID_PAGAMENTO: int
    NUMERO_PEDIDO: int
    FORMA_PAGTO: str
    ID_CAIXA: int
    VALOR_PAGO: float
    CODIGO_NSU: str
    # dd/mm/aaaa hh:mm do lançamento (tb_pedido_pagamento.DATA_HORA)
    DATA_HORA: str = ''

@dataclass
class editPedido(DataclassModel):
    NUMERO_PEDIDO: int
    ID_CLIENTE: int
    NOME_CLIENTE: str
    ID_ENDERECO: int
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
    TIPO_ADICIONAL: str

