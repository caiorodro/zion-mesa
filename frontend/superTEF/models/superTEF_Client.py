from typing import List
from dataclasses import dataclass

@dataclass
class superTEF_Client:
    cliente_chave: str
    pos_id: int
    formasPagto: List[str]