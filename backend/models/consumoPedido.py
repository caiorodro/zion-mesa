from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class consumoPedido(DataclassModel):
    NUMERO_PEDIDO: int
    NUMERO_MESA: int
    DATA_HORA: str
    ID_CLIENTE: int
    NOME_CLIENTE: str
    ENDERECO_CLIENTE: str
    BAIRRO_CLIENTE: str
    TELEFONE_CLIENTE: str
    ID_ENDERECO: int
    ORIGEM: str
    STATUS_PEDIDO: int
    ID_CAIXA: int
    PERCENTUAL_SERVICO: float

