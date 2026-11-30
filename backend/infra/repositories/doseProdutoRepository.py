"""Acesso a dados da tabela tb_dose_produto."""

from types import SimpleNamespace
from typing import List

from infra import db


class DoseProdutoRepository:
    def listar_por_produto_dose(self, id_produto_dose: int, conn=None) -> List[SimpleNamespace]:
        """Correção: a consulta original (views/pedido.py) não trazia DOSE_ML
        (só ID_PRODUTO e ID_PRODUTO_DOSE), mas o código logo abaixo acessava
        item1.DOSE_ML — levantava AttributeError sempre que um produto vendido
        por dose entrava aqui (baixa de estoque quebrava para esses produtos)."""
        sql = (
            "SELECT ID_PRODUTO, ID_PRODUTO_DOSE, DOSE_ML FROM tb_dose_produto WHERE ID_PRODUTO_DOSE = %s"
        )
        params = (id_produto_dose,)

        if conn is not None:
            return db.query_all_in(conn, sql, params, map_cls=SimpleNamespace)
        return db.query_all(sql, params, map_cls=SimpleNamespace)
