from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass(slots=True)
class ProductOptional:
    id_opcional: int
    id_produto: int
    descricao: str
    valor_opcional: float


@dataclass(slots=True)
class SelectedOptional:
    optional: ProductOptional
    qtde: int = 0

    @property
    def id_opcional(self) -> int:
        return self.optional.id_opcional

    @property
    def descricao(self) -> str:
        return self.optional.descricao

    @property
    def valor_opcional(self) -> float:
        return self.optional.valor_opcional

    @property
    def valor_total(self) -> float:
        return self.optional.valor_opcional * max(0, int(self.qtde or 0))


@dataclass(slots=True)
class Product:
    id_produto: int
    descricao: str
    descricao_abreviada: str
    preco: float
    foto_url: str = ""
    id_tributo: int = 0
    codigo_produto: str = ""


@dataclass(slots=True)
class OrderItem:
    product: Product
    qtde: int = 0
    selected_optionals: List[SelectedOptional] = field(default_factory=list)
    observacao: str = ""

    @property
    def adicional_total(self) -> float:
        return sum(item.valor_total for item in self.selected_optionals)

    @property
    def adicional_unitario(self) -> float:
        if self.qtde <= 0:
            return 0.0
        return self.adicional_total / self.qtde

    @property
    def valor_unitario(self) -> float:
        return self.product.preco + self.adicional_unitario

    @property
    def valor_total(self) -> float:
        return (self.product.preco * self.qtde) + self.adicional_total
