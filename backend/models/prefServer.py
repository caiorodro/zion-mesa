from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class prefServer(DataclassModel):
    SERVER: str
    PORT: int
    PORT_MYSQL: int
    DB_NAME: str
