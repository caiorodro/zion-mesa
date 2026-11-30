from dataclasses import dataclass
from typing import List

from models.dataclassModel import DataclassModel
from models.pedidoPagamento import pedidoPagamento

@dataclass
class fechamentoMesa(DataclassModel):
    NUMERO_PEDIDO: int
    NUMERO_PESSOAS: int
    TAXA_SERVICO: float
    PAGAMENTOS: List[pedidoPagamento]
    NUMERO_MESA: int = 0
    NOME_MESA: str = ""
    TOTAL_PEDIDO: float = 0.0
    ORIGEM: str = "Mesa"