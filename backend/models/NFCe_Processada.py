from __future__ import annotations
from dataclasses import dataclass
from models.dataclassModel import DataclassModel
@dataclass
class NFCe_Processada(DataclassModel):
    NUMERO_PEDIDO: int
    NUMERO_NF: int
    PROTOCOLO_AUTORIZACAO: str
    DATA_AUTORIZACAO: str
    MENSAGEM: str
