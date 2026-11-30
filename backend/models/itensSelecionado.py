from __future__ import annotations
from typing import List
from dataclasses import dataclass
from models.dataclassModel import DataclassModel

@dataclass
class itensSelecionados(DataclassModel):
    IDs: List[int]
