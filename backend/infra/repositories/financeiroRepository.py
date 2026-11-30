"""Acesso a dados da tabela tb_financeiro."""

from datetime import datetime

from infra import db


class FinanceiroRepository:
    def deletar_por_numero_comanda(self, numero_comanda: int, conn=None) -> None:
        sql = "DELETE FROM tb_financeiro WHERE NUMERO_COMANDA = %s"
        params = (numero_comanda,)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def inserir(
        self, data_vencimento, historico, id_plano, valor, valor_desconto, valor_total,
        numero_comanda, conn=None
    ) -> int:
        sql = (
            "INSERT INTO tb_financeiro "
            "(DATA_LANCAMENTO, DATA_VENCIMENTO, DATA_PAGAMENTO, HISTORICO, ID_PLANO, VALOR, "
            "VALOR_DESCONTO, VALOR_ACRESCIMO, VALOR_TOTAL, CREDITO_DEBITO, NUMERO_SEQ_NF_ENTRADA, "
            "ID_EMPRESA, NUMERO_COMANDA) VALUES (%s, %s, %s, %s, %s, %s, %s, 0, %s, 0, 0, 1, %s)"
        )
        params = (
            datetime.today(), data_vencimento, datetime(1901, 1, 1), historico, id_plano,
            valor, valor_desconto, valor_total, numero_comanda
        )

        if conn is not None:
            return db.execute_in(conn, sql, params)
        return db.execute(sql, params)
