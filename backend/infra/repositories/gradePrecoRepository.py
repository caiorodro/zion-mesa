"""Acesso a dados da tabela tb_grade_produto (grade de preço por quantidade)."""

from types import SimpleNamespace
from typing import List

from infra import db


class GradePrecoRepository:
    def buscar_preco_vigente(self, id_produto: int, qtde: float) -> List[SimpleNamespace]:
        """Faixas de tb_grade_produto que cobrem `qtde` para o produto — usado
        por produto.getPrecoAtacado()."""
        sql = (
            "SELECT ID_PRODUTO, QTDE_INICIAL, QTDE_FINAL, PRECO_VENDA FROM tb_grade_produto "
            "WHERE ID_PRODUTO = %s AND QTDE_INICIAL <= %s AND QTDE_FINAL > %s"
        )
        return db.query_all(sql, (id_produto, qtde, qtde), map_cls=SimpleNamespace)
