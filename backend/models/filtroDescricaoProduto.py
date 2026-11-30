from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class filtroDescricaoProduto(DataclassModel):
    DESCRICAO: str
