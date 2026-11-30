from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class itemTributo(DataclassModel):
    NUMERO_ITEM: int
    ID_TRIBUTO: int
