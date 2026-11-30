"""Acesso a dados da tabela tb_associacao_produto."""

from types import SimpleNamespace
from typing import List

from infra import db


class AssociacaoProdutoRepository:
    def listar_por_produto(self, id_produto: int, conn=None) -> List[SimpleNamespace]:
        sql = (
            "SELECT ID_PRODUTO, ID_PRODUTO_ESTOQUE FROM tb_associacao_produto WHERE ID_PRODUTO = %s"
        )
        params = (id_produto,)

        if conn is not None:
            return db.query_all_in(conn, sql, params, map_cls=SimpleNamespace)
        return db.query_all(sql, params, map_cls=SimpleNamespace)
