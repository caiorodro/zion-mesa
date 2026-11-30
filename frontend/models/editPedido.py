from typing import List
from dataclasses import dataclass

@dataclass
class editItemPedido:
    NUMERO_ITEM: int
    NUMERO_PEDIDO: int
    ID_PRODUTO: int
    ID_TRIBUTO: int
    DESCRICAO_PRODUTO: str
    QTDE: int
    PRECO: float
    TOTAL: float
    DATA_HORA: str = ''  # dd/mm/aaaa hh:mm do lançamento

@dataclass
class editPedidoPagamento:
    ID_PAGAMENTO: int
    NUMERO_PEDIDO: int
    FORMA_PAGTO: str
    ID_CAIXA: int
    VALOR_PAGO: float
    CODIGO_NSU: str
    DATA_HORA: str = ''  # dd/mm/aaaa hh:mm do lançamento

@dataclass
class editPedido:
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
