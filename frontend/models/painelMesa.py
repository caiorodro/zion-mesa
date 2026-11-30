from typing import Optional 
from models.listaDeMesa import listaDeMesa
from dataclasses import dataclass

@dataclass
class painelMesa:
    NUMERO_MESA: int
    NOME_MESA: str
    MESA_PREENCHIDA: Optional[listaDeMesa]
    MESA_LIVRE: Optional[int]
    ORDEM: int
