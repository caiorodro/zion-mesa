"""Acesso a dados da tabela tb_fila_comanda."""

from infra import db


class FilaComandaRepository:
    def inserir(self, numero_comanda: int, processado: int, conn=None) -> int:
        sql = "INSERT INTO tb_fila_comanda (ID_FILA, NUMERO_COMANDA, PROCESSADO) VALUES (0, %s, %s)"
        params = (numero_comanda, processado)

        if conn is not None:
            return db.execute_in(conn, sql, params)
        return db.execute(sql, params)
