"""Acesso a dados da tabela tb_fechamento_caixa."""

from types import SimpleNamespace
from typing import List

from infra import db

_COLUNAS = (
    "ID_FECHAMENTO, ID_ABERTURA, FORMA_PAGTO, VALOR_FECHAMENTO, DATA_FECHAMENTO, DIFERENCA, "
    "ID_FECHAMENTO_LOCAL, ID_TERMINAL"
)


class FechamentoCaixaRepository:
    def listar_por_abertura(self, id_abertura: int) -> List[SimpleNamespace]:
        """Usado por Caixa.buscaFechamento() — só precisa de DATA_FECHAMENTO,
        mas mantém a mesma consulta (linha completa) do original."""
        sql = f"SELECT {_COLUNAS} FROM tb_fechamento_caixa WHERE ID_ABERTURA = %s"
        return db.query_all(sql, (id_abertura,), map_cls=SimpleNamespace)

    def listar_por_abertura_e_forma(self, id_abertura: int, forma_pagto: str) -> List[SimpleNamespace]:
        sql = f"SELECT {_COLUNAS} FROM tb_fechamento_caixa WHERE ID_ABERTURA = %s AND FORMA_PAGTO = %s"
        return db.query_all(sql, (id_abertura, forma_pagto), map_cls=SimpleNamespace)

    def inserir(self, id_abertura, forma_pagto, valor_fechamento, data_fechamento, diferenca, conn=None) -> int:
        sql = (
            "INSERT INTO tb_fechamento_caixa "
            "(ID_FECHAMENTO, ID_ABERTURA, FORMA_PAGTO, VALOR_FECHAMENTO, DATA_FECHAMENTO, DIFERENCA, "
            "ID_FECHAMENTO_LOCAL, ID_TERMINAL) VALUES (0, %s, %s, %s, %s, %s, 0, 0)"
        )
        params = (id_abertura, forma_pagto, valor_fechamento, data_fechamento, diferenca)

        if conn is not None:
            return db.execute_in(conn, sql, params)
        return db.execute(sql, params)
