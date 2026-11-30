from __future__ import annotations
from dataclasses import dataclass, field
from typing import List

@dataclass
class listaDeMesa:
    NUMERO_PEDIDO: int
    MESA: int
    DATA_HORA: str
    NOME_MESA: str
    ORIGEM: str
    MESA_FECHADA: int
    TOTAL_PEDIDO: float
    TOTAL_PAGO: float
    ID_CAIXA: int
    VALOR_ADICIONAL: float
    PAGAMENTOS: str
    DESCONTO: float
    ITENS: List[str] = field(default_factory=list)
