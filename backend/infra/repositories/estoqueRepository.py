"""Acesso a dados da tabela tb_estoque."""

from datetime import datetime

from infra import db


class EstoqueRepository:
    def inserir_movimento(self, id_produto: int, movimento: int, qtde, numero_comanda: int, saldo, conn=None) -> int:
        sql = (
            "INSERT INTO tb_estoque "
            "(ID_ESTOQUE, DATA_ESTOQUE, ID_PRODUTO, MOVIMENTO, QTDE_ESTOQUE, ID_FORNECEDOR, ID_EMPRESA, "
            "SALDO, NUMERO_COMANDA, PRECO_CUSTO, CONTAGEM) VALUES (0, %s, %s, %s, %s, NULL, 1, %s, %s, 0.00, 0)"
        )
        params = (datetime.today(), id_produto, movimento, qtde, saldo, numero_comanda)

        if conn is not None:
            return db.execute_in(conn, sql, params)
        return db.execute(sql, params)

    def somar_qtde(self, id_produto: int, movimento: int) -> float:
        """SUM(QTDE_ESTOQUE) para o produto/movimento informado (0=entrada,
        1=saída) — usado por produto.buscaSaldoProduto(). 0 quando não há
        nenhum lançamento (SUM de conjunto vazio vem None do MySQL)."""
        sql = (
            "SELECT SUM(QTDE_ESTOQUE) AS TOTAL FROM tb_estoque "
            "WHERE ID_PRODUTO = %s AND MOVIMENTO = %s"
        )
        row = db.query_one(sql, (id_produto, movimento))
        total = row["TOTAL"] if row else None
        return float(total) if total is not None else 0.0
