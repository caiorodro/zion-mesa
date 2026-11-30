from dataclasses import dataclass

@dataclass
class POSDetail:
    cliente_chave: str
    status: int
    nome: str

@dataclass
class POSResponse:
    nome: str
    softhouse_id: int
    cliente_id: int
    chave: str
    status: int
    updated_at: str
    created_at: str
    id: int