from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class pedidosPorStatus(DataclassModel):
    STATUS: str
    COUNT: int
