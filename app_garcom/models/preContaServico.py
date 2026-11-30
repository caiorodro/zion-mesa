from __future__ import annotations

from dataclasses import dataclass

from models.dataclassModel import DataclassModel


@dataclass
class preContaServico(DataclassModel):
    NUMERO_PEDIDO: int
    TAXA_SERVICO: float
    NUMERO_PESSOAS: int
