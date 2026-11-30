"""Acesso a dados da tabela tb_item_pedido."""

from types import SimpleNamespace
from typing import List, Optional

from infra import db
from base.mapTable import mapItemPedido

_COLUNAS = (
    "NUMERO_ITEM, NUMERO_PEDIDO, ID_PRODUTO, CODIGO_PRODUTO, QTDE, PRECO_UNITARIO, VALOR_TOTAL, "
    "ID_TRIBUTO, OBS_ITEM, ID_ITEM_LOCAL, ID_TERMINAL"
)


class ItemPedidoRepository:
    def listar_por_pedido(self, numero_pedido: int, conn=None) -> List[mapItemPedido]:
        sql = f"SELECT {_COLUNAS} FROM tb_item_pedido WHERE NUMERO_PEDIDO = %s"
        params = (numero_pedido,)

        if conn is not None:
            return db.query_all_in(conn, sql, params, map_cls=mapItemPedido)
        return db.query_all(sql, params, map_cls=mapItemPedido)

    def listar_por_pedido_ordenado(self, numero_pedido: int) -> List[mapItemPedido]:
        sql = f"SELECT {_COLUNAS} FROM tb_item_pedido WHERE NUMERO_PEDIDO = %s ORDER BY NUMERO_ITEM"
        return db.query_all(sql, (numero_pedido,), map_cls=mapItemPedido)

    def listar_valores_totais(self, numero_pedido: int) -> List[SimpleNamespace]:
        """Só a coluna VALOR_TOTAL, uma linha por item — usado onde o view
        original soma em Python (com regras de arredondamento/None distintas
        por chamada, então a soma continua sendo feita fora do repositório)."""
        sql = "SELECT VALOR_TOTAL FROM tb_item_pedido WHERE NUMERO_PEDIDO = %s"
        return db.query_all(sql, (numero_pedido,), map_cls=SimpleNamespace)

    def existe_para_pedido(self, numero_pedido: int) -> bool:
        sql = "SELECT ID_PRODUTO, QTDE FROM tb_item_pedido WHERE NUMERO_PEDIDO = %s LIMIT 1"
        return db.query_one(sql, (numero_pedido,)) is not None

    def listar_com_produto_e_foto(self, numero_pedido: int) -> List[dict]:
        sql = (
            "SELECT ip.NUMERO_ITEM AS NUMERO_ITEM, pr.DESCRICAO_PRODUTO AS DESCRICAO_PRODUTO, "
            "ip.OBS_ITEM AS OBS_ITEM, ip.QTDE AS QTDE, ip.VALOR_TOTAL AS VALOR_TOTAL, "
            "cd.FOTO_PRODUTO AS FOTO_PRODUTO "
            "FROM tb_item_pedido ip "
            "INNER JOIN tb_produto pr ON ip.ID_PRODUTO = pr.ID_PRODUTO "
            "LEFT JOIN tb_cardapio_digital cd ON cd.ID_PRODUTO = pr.ID_PRODUTO "
            "WHERE ip.NUMERO_PEDIDO = %s"
        )
        return db.query_all(sql, (numero_pedido,))

    def listar_com_produto_por_pedidos(self, numeros_pedido: List[int]) -> List[SimpleNamespace]:
        """NUMERO_PEDIDO/NUMERO_ITEM/QTDE/VALOR_TOTAL/DESCRICAO_PRODUTO para
        vários pedidos de uma vez (LEFT JOIN — item aparece mesmo se o produto
        tiver sido excluído) — usado por pedidoMesa.listaMesas()."""
        if not numeros_pedido:
            return []

        placeholders = ", ".join(["%s"] * len(numeros_pedido))
        sql = (
            "SELECT ip.NUMERO_PEDIDO AS NUMERO_PEDIDO, ip.NUMERO_ITEM AS NUMERO_ITEM, "
            "ip.QTDE AS QTDE, ip.VALOR_TOTAL AS VALOR_TOTAL, pr.DESCRICAO_PRODUTO AS DESCRICAO_PRODUTO "
            "FROM tb_item_pedido ip LEFT JOIN tb_produto pr ON pr.ID_PRODUTO = ip.ID_PRODUTO "
            f"WHERE ip.NUMERO_PEDIDO IN ({placeholders}) ORDER BY ip.NUMERO_PEDIDO, ip.NUMERO_ITEM"
        )
        return db.query_all(sql, tuple(numeros_pedido), map_cls=SimpleNamespace)

    def listar_produtos_por_numeros_item(self, numeros_item: List[int]) -> List[SimpleNamespace]:
        """NUMERO_ITEM/NUMERO_PEDIDO/ID_PRODUTO para uma lista de itens — usado
        por pedidoMesa.enviaPedidoCozinha() para traduzir NUMERO_ITEM
        (tb_item_pedido) em ID_ATENDIMENTO (tb_atendimento_comanda)."""
        if not numeros_item:
            return []

        placeholders = ", ".join(["%s"] * len(numeros_item))
        sql = f"SELECT NUMERO_ITEM, NUMERO_PEDIDO, ID_PRODUTO FROM tb_item_pedido WHERE NUMERO_ITEM IN ({placeholders})"
        return db.query_all(sql, tuple(numeros_item), map_cls=SimpleNamespace)

    def buscar_por_numero_item(self, numero_item: int, conn=None) -> Optional[mapItemPedido]:
        sql = f"SELECT {_COLUNAS} FROM tb_item_pedido WHERE NUMERO_ITEM = %s"
        params = (numero_item,)

        if conn is not None:
            return db.query_one_in(conn, sql, params, map_cls=mapItemPedido)
        return db.query_one(sql, params, map_cls=mapItemPedido)

    def inserir(
        self, numero_pedido, id_produto, codigo_produto, qtde, preco_unitario, valor_total,
        id_tributo, obs_item, id_item_local, id_terminal, conn=None
    ) -> int:
        sql = (
            "INSERT INTO tb_item_pedido "
            "(NUMERO_ITEM, NUMERO_PEDIDO, ID_PRODUTO, CODIGO_PRODUTO, QTDE, PRECO_UNITARIO, "
            "VALOR_TOTAL, ID_TRIBUTO, OBS_ITEM, ID_ITEM_LOCAL, ID_TERMINAL) "
            "VALUES (0, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
        )
        params = (
            numero_pedido, id_produto, codigo_produto, qtde, preco_unitario, valor_total,
            id_tributo, obs_item, id_item_local, id_terminal
        )

        if conn is not None:
            return db.execute_in(conn, sql, params)
        return db.execute(sql, params)

    def deletar_por_numero_item(self, numero_item: int, conn=None) -> None:
        sql = "DELETE FROM tb_item_pedido WHERE NUMERO_ITEM = %s"
        params = (numero_item,)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def atualizar_tributo(self, numero_item: int, id_tributo: int) -> None:
        sql = "UPDATE tb_item_pedido SET ID_TRIBUTO = %s WHERE NUMERO_ITEM = %s"
        db.execute(sql, (id_tributo, numero_item))
