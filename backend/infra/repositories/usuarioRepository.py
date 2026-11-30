"""Acesso a dados da tabela tb_usuario."""

from types import SimpleNamespace
from typing import List

from infra import db


class UsuarioRepository:
    def listar_ativos(self) -> List[SimpleNamespace]:
        sql = (
            "SELECT ID_USUARIO, NOME_USUARIO FROM tb_usuario "
            "WHERE USUARIO_ATIVO = 1 ORDER BY NOME_USUARIO"
        )
        return db.query_all(sql, map_cls=SimpleNamespace)

    def zerar_caixa_delivery(self, conn) -> None:
        """UPDATE sem WHERE — zera CAIXA_DELIVERY de todos os usuários. Mesmo
        comportamento (bruto) do código original em Caixa.gravaAberturaCaixa()."""
        db.execute_in(conn, "UPDATE tb_usuario SET CAIXA_DELIVERY = 0")

    def marcar_caixa_delivery(self, id_usuario: int, conn) -> None:
        db.execute_in(conn, "UPDATE tb_usuario SET CAIXA_DELIVERY = 1 WHERE ID_USUARIO = %s", (id_usuario,))
