from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class pagamentoPedido(DataclassModel):
    NUMERO_PEDIDO: int
    ID_PAGAMENTO: int
    ID_FORMA: int
    DESCRICAO_FORMA: str
    VALOR_PAGO: float
    CODIGO_AUTORIZACAO: str
    BANDEIRA: str
    DATA_AUTORIZACAO: str
    # Só saída (listaPagamentos): dd/mm/aaaa hh:mm em que o pagamento foi
    # lançado. Na entrada (addItemPagamento) é ignorado — o backend grava a
    # hora do servidor.
    DATA_HORA: str = ''
