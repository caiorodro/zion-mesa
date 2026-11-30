from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class impressaoSangria(DataclassModel):
    DATA_SANGRIA: str
    VALOR_SANGRIA: float
    DESCRICAO_CAIXA: str
    USUARIO_CAIXA: str
    CAIXA_DE: str
