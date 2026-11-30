from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class nsu(DataclassModel):
    ID_PAGAMENTO: int
    NSU: str
