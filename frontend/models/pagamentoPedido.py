from dataclasses import dataclass

@dataclass
class pagamentoPedido:
    NUMERO_PEDIDO: int
    ID_PAGAMENTO: int
    ID_FORMA: int
    DESCRICAO_FORMA: str
    VALOR_PAGO: float
    CODIGO_AUTORIZACAO: str
    BANDEIRA: str
    DATA_AUTORIZACAO: str
    DATA_HORA: str = ''  # só leitura: dd/mm/aaaa hh:mm do lançamento (o backend grava a hora dele)