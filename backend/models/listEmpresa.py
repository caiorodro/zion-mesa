from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class listEmpresa(DataclassModel):
    ID_EMPRESA: int
    NOME_FANTASIA: str
    CNPJ: str
    STATUS: str
