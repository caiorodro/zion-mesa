"""Acesso a dados da tabela tb_pedido_pagamento."""

from types import SimpleNamespace
from typing import List, Optional

from infra import db
from base.mapTable import mapPedidoPagamento

_COLUNAS = (
    "ID_PAGAMENTO, NUMERO_PEDIDO, DATA_HORA, FORMA_PAGTO, VALOR_PAGO, ID_CAIXA, ORIGEM, "
    "ID_PAGAMENTO_LOCAL, ID_TERMINAL, CODIGO_NSU, VALOR_PAGO_STONE, DATA_AUTORIZACAO, BANDEIRA"
)


class PedidoPagamentoRepository:
    def listar_por_pedido(self, numero_pedido: int, conn=None) -> List[mapPedidoPagamento]:
        sql = f"SELECT {_COLUNAS} FROM tb_pedido_pagamento WHERE NUMERO_PEDIDO = %s"
        params = (numero_pedido,)

        if conn is not None:
            return db.query_all_in(conn, sql, params, map_cls=mapPedidoPagamento)
        return db.query_all(sql, params, map_cls=mapPedidoPagamento)

    def listar_por_pedidos(self, numeros_pedido: List[int]) -> List[SimpleNamespace]:
        """NUMERO_PEDIDO/FORMA_PAGTO/VALOR_PAGO para vários pedidos de uma vez
        — usado por pedidoMesa.listaMesas()."""
        if not numeros_pedido:
            return []

        placeholders = ", ".join(["%s"] * len(numeros_pedido))
        sql = (
            "SELECT NUMERO_PEDIDO, FORMA_PAGTO, VALOR_PAGO FROM tb_pedido_pagamento "
            f"WHERE NUMERO_PEDIDO IN ({placeholders})"
        )
        return db.query_all(sql, tuple(numeros_pedido), map_cls=SimpleNamespace)

    def listar_valores_pagos(self, numero_pedido: int) -> List[SimpleNamespace]:
        sql = "SELECT NUMERO_PEDIDO, VALOR_PAGO FROM tb_pedido_pagamento WHERE NUMERO_PEDIDO = %s"
        return db.query_all(sql, (numero_pedido,), map_cls=SimpleNamespace)

    def buscar_por_id(self, id_pagamento: int) -> Optional[SimpleNamespace]:
        sql = "SELECT NUMERO_PEDIDO FROM tb_pedido_pagamento WHERE ID_PAGAMENTO = %s"
        return db.query_one(sql, (id_pagamento,), map_cls=SimpleNamespace)

    def inserir(
        self, numero_pedido, data_hora, forma_pagto, valor_pago, id_caixa, origem,
        codigo_nsu, valor_pago_stone, data_autorizacao, bandeira, conn=None
    ) -> int:
        sql = (
            "INSERT INTO tb_pedido_pagamento "
            "(ID_PAGAMENTO, NUMERO_PEDIDO, DATA_HORA, FORMA_PAGTO, VALOR_PAGO, ID_CAIXA, ORIGEM, "
            "ID_PAGAMENTO_LOCAL, ID_TERMINAL, CODIGO_NSU, VALOR_PAGO_STONE, DATA_AUTORIZACAO, "
            "BANDEIRA) VALUES (0, %s, %s, %s, %s, %s, %s, 0, 0, %s, %s, %s, %s)"
        )
        params = (
            numero_pedido, data_hora, forma_pagto, valor_pago, id_caixa, origem,
            codigo_nsu, valor_pago_stone, data_autorizacao, bandeira
        )

        if conn is not None:
            return db.execute_in(conn, sql, params)
        return db.execute(sql, params)

    def deletar_por_id(self, id_pagamento: int, conn=None) -> None:
        sql = "DELETE FROM tb_pedido_pagamento WHERE ID_PAGAMENTO = %s"
        params = (id_pagamento,)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def deletar_por_pedido(self, numero_pedido: int, conn=None) -> None:
        sql = "DELETE FROM tb_pedido_pagamento WHERE NUMERO_PEDIDO = %s"
        params = (numero_pedido,)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def atualizar_valor_pago_stone(self, id_pagamento: int, valor) -> None:
        sql = "UPDATE tb_pedido_pagamento SET VALOR_PAGO_STONE = %s WHERE ID_PAGAMENTO = %s"
        db.execute(sql, (valor, id_pagamento))

    def listar_formas_finalizadas_no_caixa(self, id_caixa: int) -> List[SimpleNamespace]:
        """FORMA_PAGTO dos pagamentos de pedidos finalizados (STATUS_PEDIDO=3)
        do caixa — usado por Caixa.busca_Formas_de_Pagto_no_Caixa()."""
        sql = (
            "SELECT pg.FORMA_PAGTO AS FORMA_PAGTO FROM tb_pedido_pagamento pg "
            "INNER JOIN tb_pedido p ON pg.NUMERO_PEDIDO = p.NUMERO_PEDIDO "
            "WHERE p.STATUS_PEDIDO = 3 AND p.ID_CAIXA = %s"
        )
        return db.query_all(sql, (id_caixa,), map_cls=SimpleNamespace)

    def somar_por_forma_no_caixa(self, id_caixa: int, forma_pagto: str) -> List[SimpleNamespace]:
        sql = (
            "SELECT pg.FORMA_PAGTO AS FORMA_PAGTO, SUM(pg.VALOR_PAGO) AS TOTAL_PAGO "
            "FROM tb_pedido_pagamento pg INNER JOIN tb_pedido p ON pg.NUMERO_PEDIDO = p.NUMERO_PEDIDO "
            "WHERE p.STATUS_PEDIDO = 3 AND p.ID_CAIXA = %s AND pg.FORMA_PAGTO = %s "
            "GROUP BY pg.FORMA_PAGTO"
        )
        return db.query_all(sql, (id_caixa, forma_pagto), map_cls=SimpleNamespace)

    def totais_agrupados_por_forma_e_origem(self, id_caixa: int) -> List[SimpleNamespace]:
        """SUM(VALOR_PAGO) por FORMA_PAGTO/ORIGEM dos pedidos finalizados do
        caixa — usado por Caixa.getResumoFechamentoPorOrigem()."""
        sql = (
            "SELECT pg.FORMA_PAGTO AS FORMA_PAGTO, pg.ORIGEM AS ORIGEM, SUM(pg.VALOR_PAGO) AS TOTAL_PAGO "
            "FROM tb_pedido_pagamento pg INNER JOIN tb_pedido p ON pg.NUMERO_PEDIDO = p.NUMERO_PEDIDO "
            "WHERE p.STATUS_PEDIDO = 3 AND p.ID_CAIXA = %s GROUP BY pg.FORMA_PAGTO, pg.ORIGEM"
        )
        return db.query_all(sql, (id_caixa,), map_cls=SimpleNamespace)

    def listar_finalizados_por_forma_no_caixa(self, id_caixa: int, forma_pagto: str) -> List[SimpleNamespace]:
        sql = (
            "SELECT p.NUMERO_PEDIDO AS NUMERO_PEDIDO, p.DATA_HORA AS DATA_HORA, "
            "p.STATUS_PEDIDO AS STATUS_PEDIDO, p.NOME_CLIENTE AS NOME_CLIENTE, "
            "p.TOTAL_PEDIDO AS TOTAL_PEDIDO, pg.VALOR_PAGO AS VALOR_PAGO, pg.CODIGO_NSU AS CODIGO_NSU, "
            "pg.ID_PAGAMENTO AS ID_PAGAMENTO, pg.VALOR_PAGO_STONE AS VALOR_PAGO_STONE "
            "FROM tb_pedido_pagamento pg INNER JOIN tb_pedido p ON pg.NUMERO_PEDIDO = p.NUMERO_PEDIDO "
            "WHERE p.ID_CAIXA = %s AND pg.FORMA_PAGTO = %s AND p.STATUS_PEDIDO = 3"
        )
        return db.query_all(sql, (id_caixa, forma_pagto), map_cls=SimpleNamespace)

    def atualizar_nsu(self, id_pagamento: int, nsu: str) -> None:
        sql = "UPDATE tb_pedido_pagamento SET CODIGO_NSU = %s WHERE ID_PAGAMENTO = %s"
        db.execute(sql, (nsu, id_pagamento))

    def atualizar_caixa_por_pedido(self, numero_pedido: int, id_caixa: int, conn=None) -> None:
        sql = "UPDATE tb_pedido_pagamento SET ID_CAIXA = %s WHERE NUMERO_PEDIDO = %s"
        params = (id_caixa, numero_pedido)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)
