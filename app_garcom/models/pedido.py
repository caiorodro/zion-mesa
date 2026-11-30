from dataclasses import dataclass

@dataclass
class Pedido:
    NUMERO_PEDIDO: int
    DATA_HORA: str
    DATA_ENTREGA: str
    DATA_HORA_AGENDA: str
    TEMPO_ENTREGA: str
    TEMPO_RETIRADA_LOJA: str
    TEMPO_MOTOBOY_CAMINHO: str
    ID_CLIENTE: int
    ID_ENDERECO: int
    CPF: str
    IE: str
    NOME_CLIENTE: str
    ENDERECO_CLIENTE: str
    BAIRRO_CLIENTE: str
    TELEFONE_CLIENTE: str
    LATITUDE: float
    LONGITUDE: float
    ORIGEM: str
    ID_CAIXA: int
    STATUS_PEDIDO: int
    NUMERO_PESSOAS: int
    NUMERO_VENDA: int
    TIPO_ADICIONAL: str
    TOTAL_PRODUTOS: float
    TROCO: float
    DESCONTO: float
    ADICIONAL: float
    TAXA_ENTREGA: float
    TOTAL_PEDIDO: float
    MOTIVO_DEVOLUCAO: str
    ID_TRANSPORTE: int
    INFO_ADICIONAL: str
    NUMERO_PEDIDO_ZE_DELIVERY: int
    NUMERO_PEDIDO_DELIVERY: int
    NUMERO_PEDIDO_LALAMOVE: str
    NUMERO_PEDIDO_IFOOD: str
    ID_PEDIDO_IFOOD: str
    TIPO_PEDIDO_IFOOD: int
    CODIGO_IDENTIFICACAO_IFOOD: str
    ORDER_NUMBER_GOOMER: int
    ID_PEDIDO_GOOMER: int
    ORDER_NUMBER_WABIZ: int
    INTERNAL_KEY_WABIZ: str
    ORDER_NUMBER_RAPPI: int
    REQUEST_ID_FATTORINO: str
    INTERNAL_KEY_ZION: str
    MOTIVO_CANCELAMENTO: str
    COMENTARIOS_AVALIACAO: str
    NOTA_AVALIACAO: int
    ORDEM_ROTEIRO: int
    TEMPO_ATENDIMENTO_ROBO: str
    TEMPO_ENTREGA_PEDIDO: str
    ID_PEDIDO_LOCAL: int
    ID_TERMINAL: int
    NUMERO_MESA: str
    NOME_MESA: str
    IMPRESSAO_COZINHA: int

@dataclass
class itemPedido:
    NUMERO_ITEM: int
    NUMERO_PEDIDO: int
    ID_PRODUTO: int
    ID_TRIBUTO: int
    CODIGO_PRODUTO:str
    QTDE: int
    PRECO_UNITARIO: float
    VALOR_TOTAL: float
    OBS_ITEM: str
    ID_ITEM_LOCAL: int
    ID_TERMINAL: int


# Alias para compatibilidade com contratos que usam nome minusculo.
pedido = Pedido