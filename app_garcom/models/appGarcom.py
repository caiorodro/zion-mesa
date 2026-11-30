from __future__ import annotations

from dataclasses import dataclass
from typing import List

from models.dataclassModel import DataclassModel
from models.itemPedido import itemPedido
from models.pedido import pedido


@dataclass
class appGarcom(DataclassModel):
    pedido: pedido
    itens: List[itemPedido]
