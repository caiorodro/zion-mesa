from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class filtroFormasPagtoCaixa(DataclassModel):
    ID_CAIXA: int
    FORMA_PAGTO: str
    NUMERO_IMPRESSORA: int

