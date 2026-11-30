"""Acesso a dados da tabela tb_reforco_caixa."""

from typing import List, Optional

from infra import db


class ReforcoRepository:
    def somar_por_abertura(self, id_abertura: int) -> Optional[float]:
        sql = "SELECT SUM(VALOR_REFORCO) AS TOTAL FROM tb_reforco_caixa WHERE ID_ABERTURA = %s"
        row = db.query_one(sql, (id_abertura,))
        total = row["TOTAL"] if row else None
        return float(total) if total is not None else None

    def listar_por_abertura_desde(self, id_abertura: int, data_inicio) -> List[dict]:
        """Reforços do caixa a partir de uma data, mais recentes primeiro --
        usado por Reforco.listReforco() (mesmo filtro do Zion Delivery)."""
        sql = (
            "SELECT r.ID_REFORCO, r.DATA_REFORCO, r.DESCRICAO_REFORCO, r.ID_USUARIO, r.VALOR_REFORCO, "
            "r.ID_REFORCO_LOCAL, r.ID_TERMINAL, r.ID_ABERTURA, u.NOME_USUARIO "
            "FROM tb_reforco_caixa r "
            "LEFT JOIN tb_usuario u ON r.ID_USUARIO = u.ID_USUARIO "
            "WHERE r.DATA_REFORCO >= %s AND r.ID_ABERTURA = %s "
            "ORDER BY r.DATA_REFORCO DESC"
        )
        return db.query_all(sql, (data_inicio, id_abertura))

    def inserir(self, data_reforco, descricao: str, id_usuario: int, valor: float,
                id_local: int, id_terminal: int, id_abertura: int) -> int:
        sql = (
            "INSERT INTO tb_reforco_caixa "
            "(DATA_REFORCO, DESCRICAO_REFORCO, ID_USUARIO, VALOR_REFORCO, ID_REFORCO_LOCAL, ID_TERMINAL, ID_ABERTURA) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)"
        )
        return db.execute(sql, (data_reforco, descricao, id_usuario, valor, id_local, id_terminal, id_abertura))
