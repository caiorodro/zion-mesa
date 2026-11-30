from dataclasses import dataclass

@dataclass
class itemPedidoCaixa:
    NUMERO_PEDIDO: int
    NUMERO_ITEM: int
    ID_PRODUTO: int
    DESCRICAO_PRODUTO: str
    QTDE: float
    PRECO: float
    TOTAL: float
    ID_TRIBUTO: int

@dataclass
class itemPedido:
    NUMERO_ITEM: int
    NUMERO_PEDIDO: int
    ID_PRODUTO: int
    CODIGO_PRODUTO: str
    QTDE: int
    PRECO_UNITARIO: float
    VALOR_TOTAL: float
    ID_TRIBUTO: int
    OBS_ITEM: str
    ID_ITEM_LOCAL: int
    ID_TERMINAL: int
