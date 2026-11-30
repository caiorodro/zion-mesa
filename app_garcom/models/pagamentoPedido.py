from dataclasses import dataclass

from models.dataclassModel import DataclassModel


@dataclass
class pagamentoPedido(DataclassModel):
    """Contrato exigido pelo backend em POST /addItemPagamento (insere em tb_pedido_pagamento)."""

    NUMERO_PEDIDO: int
    ID_PAGAMENTO: int
    ID_FORMA: int
    DESCRICAO_FORMA: str
    VALOR_PAGO: float
    CODIGO_AUTORIZACAO: str
    BANDEIRA: str
    DATA_AUTORIZACAO: str
