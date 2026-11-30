"""Acesso a dados da tabela tb_abertura_caixa."""

from types import SimpleNamespace
from typing import List, Optional

from infra import db

_COLUNAS_COM_USUARIO = (
    "a.ID_ABERTURA, a.DATA_ABERTURA, a.VALOR_ABERTURA, a.VALOR_FECHAMENTO, "
    "a.ID_USUARIO, a.DATA_FECHAMENTO, u.NOME_USUARIO"
)
_JOIN_USUARIO = "FROM tb_abertura_caixa a INNER JOIN tb_usuario u ON a.ID_USUARIO = u.ID_USUARIO"


class AberturaCaixaRepository:
    def buscar_ultimo_aberto_do_operador_caixa(self) -> Optional[SimpleNamespace]:
        """Último caixa aberto (DATA_FECHAMENTO nulo) de um usuário com perfil
        de caixa (USUARIO_CAIXA = 1) — usado por
        pedidoMesa._get_ultimo_caixa_aberto_usuario_caixa()."""
        sql = (
            "SELECT a.ID_ABERTURA AS ID_ABERTURA FROM tb_abertura_caixa a "
            "INNER JOIN tb_usuario u ON a.ID_USUARIO = u.ID_USUARIO "
            "WHERE u.USUARIO_CAIXA = 1 AND a.DATA_FECHAMENTO IS NULL "
            "ORDER BY a.DATA_ABERTURA DESC, a.ID_ABERTURA DESC LIMIT 1"
        )
        return db.query_one(sql, map_cls=SimpleNamespace)

    def listar_abertos_desde(self, data_inicio) -> List[SimpleNamespace]:
        sql = (
            f"SELECT {_COLUNAS_COM_USUARIO} {_JOIN_USUARIO} "
            "WHERE a.DATA_ABERTURA >= %s AND a.VALOR_FECHAMENTO = 0"
        )
        return db.query_all(sql, (data_inicio,), map_cls=SimpleNamespace)

    def buscar_por_id_com_usuario(self, id_abertura: int) -> Optional[SimpleNamespace]:
        sql = f"SELECT {_COLUNAS_COM_USUARIO} {_JOIN_USUARIO} WHERE a.ID_ABERTURA = %s"
        return db.query_one(sql, (id_abertura,), map_cls=SimpleNamespace)

    def listar_ultimos_com_usuario(self, data_inicio) -> List[SimpleNamespace]:
        sql = f"SELECT {_COLUNAS_COM_USUARIO} {_JOIN_USUARIO} WHERE a.DATA_ABERTURA >= %s"
        return db.query_all(sql, (data_inicio,), map_cls=SimpleNamespace)

    def existe_aberto(self, id_abertura: int) -> bool:
        sql = "SELECT ID_ABERTURA FROM tb_abertura_caixa WHERE ID_ABERTURA = %s AND VALOR_FECHAMENTO = 0.00"
        return db.query_one(sql, (id_abertura,)) is not None

    def inserir(self, data_abertura, valor_abertura, id_usuario, conn=None) -> int:
        sql = (
            "INSERT INTO tb_abertura_caixa "
            "(ID_ABERTURA, DATA_ABERTURA, VALOR_ABERTURA, VALOR_FECHAMENTO, ID_USUARIO, DATA_FECHAMENTO) "
            "VALUES (0, %s, %s, 0, %s, NULL)"
        )
        params = (data_abertura, valor_abertura, id_usuario)

        if conn is not None:
            return db.execute_in(conn, sql, params)
        return db.execute(sql, params)

    def atualizar_fechamento(self, id_abertura: int, valor_fechamento, data_fechamento, conn=None) -> None:
        sql = "UPDATE tb_abertura_caixa SET VALOR_FECHAMENTO = %s, DATA_FECHAMENTO = %s WHERE ID_ABERTURA = %s"
        params = (valor_fechamento, data_fechamento, id_abertura)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def atualizar_impressao(self, id_abertura: int, numero_impressora: int) -> None:
        sql = "UPDATE tb_abertura_caixa SET IMPRESSAO = %s WHERE ID_ABERTURA = %s"
        db.execute(sql, (numero_impressora, id_abertura))
