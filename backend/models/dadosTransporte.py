from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class dadosTransporte(DataclassModel):
    ID_TRANSPORTE: int
    NOME_TRANSPORTE: str
    CNPJ: str
    IE: str
    ENDERECO: str
    CIDADE: str
    UF: str
    PLACA: str
    EMAIL: str

