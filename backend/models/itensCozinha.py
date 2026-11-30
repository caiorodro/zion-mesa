from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class itensCozinha(DataclassModel):
    ID_ATENDIMENTO: int
    DESCRICAO_PRODUTO: str

