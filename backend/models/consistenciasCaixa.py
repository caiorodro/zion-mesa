from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class consistenciasCaixa(DataclassModel):
    DATA_HORA: str
    DESCRICAO: str
