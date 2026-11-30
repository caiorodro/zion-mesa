from dataclasses import dataclass

@dataclass
class IMPRESSAO_PEDIDO:
    IMPRESSAO_NAO_FISCAL: int 
    IMPRESSAO_FISCAL: int
    NUMERO_IMPRESSORA: int
    NUMERO_VIAS: int
