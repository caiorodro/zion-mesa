from dataclasses import dataclass

@dataclass
class prefs:
    IMPRESSAO_PEDIDO: bool
    IMPRESSAO_FISCAL: bool
    NUMERO_IMPRESSORA: int
    PERCENTUAL_SERVICO: float
    TEF: bool
