"""Acesso a dados da tabela tb_forma_pagto."""

from types import SimpleNamespace
from typing import List, Optional

from infra import db


class FormaPagtoRepository:
    def buscar_por_descricao(self, descricao: str) -> Optional[SimpleNamespace]:
        """PAGTO_FUTURO/DIAS_PAGAMENTO/TAXA_PAGAMENTO/ID_FORMA — usado por
        pedidoMesa.gravaFinanceiro()/inserePagtoCartao(). Não usa mapFormaPagto
        (map_cls) de propósito: a classe tem um bug pré-existente em
        base/mapTable.py (`self.DESCRICAO_FORMA = DESCRICAO_FORMA,` — vírgula a
        mais transforma o valor numa tupla)."""
        sql = (
            "SELECT ID_FORMA, DESCRICAO_FORMA, PAGTO_FUTURO, DIAS_PAGAMENTO, TAXA_PAGAMENTO "
            "FROM tb_forma_pagto WHERE DESCRICAO_FORMA = %s"
        )
        return db.query_one(sql, (descricao,), map_cls=SimpleNamespace)

    def buscar_id_por_descricao(self, descricao: str) -> Optional[int]:
        sql = "SELECT ID_FORMA FROM tb_forma_pagto WHERE DESCRICAO_FORMA = %s"
        row = db.query_one(sql, (descricao,))
        return row["ID_FORMA"] if row else None

    def listar_ordenado(self) -> List[SimpleNamespace]:
        sql = "SELECT ID_FORMA, DESCRICAO_FORMA FROM tb_forma_pagto ORDER BY DESCRICAO_FORMA"
        return db.query_all(sql, map_cls=SimpleNamespace)
