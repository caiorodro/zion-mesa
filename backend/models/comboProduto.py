from __future__ import annotations
from dataclasses import dataclass

@dataclass
class comboProduto:
    ID_PRODUTO: int
    CODIGO_PRODUTO: str
    CODIGO_EAN: str
    DESCRICAO_PRODUTO: str
