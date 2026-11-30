from dataclasses import dataclass

@dataclass
class filtroFormasPagtoCaixa:
    ID_CAIXA: int
    FORMA_PAGTO: str
    NUMERO_IMPRESSORA: int