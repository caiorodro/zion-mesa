"""Acesso a dados da tabela tb_sangria."""

from typing import List, Optional

from infra import db


class SangriaRepository:
    def somar_por_abertura(self, id_abertura: int) -> Optional[float]:
        sql = "SELECT SUM(VALOR_SANGRIA) AS TOTAL FROM tb_sangria WHERE ID_ABERTURA = %s"
        row = db.query_one(sql, (id_abertura,))
        total = row["TOTAL"] if row else None
        return float(total) if total is not None else None

    def listar_para_impressao(self, id_abertura: int) -> List[dict]:
        """Sangrias do caixa com usuário e data de abertura — usado por
        Caixa.printSangria() (impressão do fechamento)."""
        sql = (
            "SELECT s.DATA_SANGRIA, s.VALOR_SANGRIA, s.DESCRICAO_SANGRIA, "
            "u.NOME_USUARIO, a.DATA_ABERTURA "
            "FROM tb_sangria s "
            "INNER JOIN tb_usuario u ON s.ID_USUARIO = u.ID_USUARIO "
            "INNER JOIN tb_abertura_caixa a ON s.ID_ABERTURA = a.ID_ABERTURA "
            "WHERE s.ID_ABERTURA = %s"
        )
        return db.query_all(sql, (id_abertura,))

    def listar_por_abertura_desde(self, id_abertura: int, data_inicio) -> List[dict]:
        """Sangrias do caixa a partir de uma data, mais recentes primeiro --
        usado por Sangria.listSangria() (mesmo filtro do Zion Delivery)."""
        sql = (
            "SELECT s.ID_SANGRIA, s.DATA_SANGRIA, s.DESCRICAO_SANGRIA, s.ID_USUARIO, s.VALOR_SANGRIA, "
            "s.ID_SANGRIA_LOCAL, s.ID_TERMINAL, s.ID_ABERTURA, u.NOME_USUARIO "
            "FROM tb_sangria s "
            "LEFT JOIN tb_usuario u ON s.ID_USUARIO = u.ID_USUARIO "
            "WHERE s.DATA_SANGRIA >= %s AND s.ID_ABERTURA = %s "
            "ORDER BY s.DATA_SANGRIA DESC"
        )
        return db.query_all(sql, (data_inicio, id_abertura))

    def inserir(self, data_sangria, descricao: str, id_usuario: int, valor: float,
                id_local: int, id_terminal: int, id_abertura: int) -> int:
        sql = (
            "INSERT INTO tb_sangria "
            "(DATA_SANGRIA, DESCRICAO_SANGRIA, ID_USUARIO, VALOR_SANGRIA, ID_SANGRIA_LOCAL, ID_TERMINAL, ID_ABERTURA) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)"
        )
        return db.execute(sql, (data_sangria, descricao, id_usuario, valor, id_local, id_terminal, id_abertura))
