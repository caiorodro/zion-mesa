from __future__ import annotations
from typing import List
from dataclasses import dataclass

from models.preConta import preConta

@dataclass
class itensSelecionados:
    IDs: List[int]
    PRE_CONTA: preConta
