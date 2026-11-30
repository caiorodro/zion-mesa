from dataclasses import dataclass

@dataclass
class totaisPorFormaPagto:
    FORMA_PAGTO: str
    TROCO: float
    TOTAL_PAGTO: float
    DESCONTO: float
    SANGRIA: float
    REFORCO: float 
    TOTAL_FINAL: float
    VALOR_FECHAMENTO: float
    DIFERENCA: float