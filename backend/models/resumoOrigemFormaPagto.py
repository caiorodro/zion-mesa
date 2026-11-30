from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class resumoOrigemFormaPagto(DataclassModel):
    FORMA_PAGTO: str
    ORIGEM: str
    TOTAL: float
