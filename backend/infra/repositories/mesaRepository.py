"""Acesso a dados da tabela tb_mesa."""

from types import SimpleNamespace
from typing import List, Optional

from infra import db

_COLUNAS = "ID_MESA, NUMERO_MESA, NOME_MESA, MESA_FECHADA, NUMERO_PEDIDO"


class MesaRepository:
    def buscar_aberta_por_numero(self, numero_mesa: str, conn=None) -> Optional[SimpleNamespace]:
        sql = f"SELECT {_COLUNAS} FROM tb_mesa WHERE NUMERO_MESA = %s AND MESA_FECHADA = 0"
        params = (numero_mesa,)

        if conn is not None:
            return db.query_one_in(conn, sql, params, map_cls=SimpleNamespace)
        return db.query_one(sql, params, map_cls=SimpleNamespace)

    def buscar_aberta_por_id(self, id_mesa: int, conn=None) -> Optional[SimpleNamespace]:
        sql = f"SELECT {_COLUNAS} FROM tb_mesa WHERE ID_MESA = %s"
        params = (id_mesa,)

        if conn is not None:
            return db.query_one_in(conn, sql, params, map_cls=SimpleNamespace)
        return db.query_one(sql, params, map_cls=SimpleNamespace)

    def buscar_aberta_por_pedido(self, numero_pedido: int, conn=None) -> Optional[SimpleNamespace]:
        sql = f"SELECT {_COLUNAS} FROM tb_mesa WHERE NUMERO_PEDIDO = %s AND MESA_FECHADA = 0"
        params = (numero_pedido,)

        if conn is not None:
            return db.query_one_in(conn, sql, params, map_cls=SimpleNamespace)
        return db.query_one(sql, params, map_cls=SimpleNamespace)

    def listar_abertas(self, numero_pedido: Optional[int] = None, nome_like: str = "") -> List[SimpleNamespace]:
        sql = f"SELECT {_COLUNAS} FROM tb_mesa WHERE MESA_FECHADA = 0"
        params: list = []

        if numero_pedido is not None:
            sql += " AND NUMERO_PEDIDO = %s"
            params.append(numero_pedido)
        elif nome_like:
            sql += " AND NOME_MESA LIKE %s"
            params.append(f"%{nome_like}%")

        sql += " ORDER BY NUMERO_MESA"

        return db.query_all(sql, tuple(params), map_cls=SimpleNamespace)

    def inserir(self, numero_mesa: str, nome_mesa: str, numero_pedido: int, conn=None) -> int:
        sql = (
            "INSERT INTO tb_mesa (ID_MESA, NUMERO_MESA, NOME_MESA, MESA_FECHADA, NUMERO_PEDIDO) "
            "VALUES (0, %s, %s, 0, %s)"
        )
        params = (numero_mesa, nome_mesa, numero_pedido)

        if conn is not None:
            return db.execute_in(conn, sql, params)
        return db.execute(sql, params)

    def atualizar_pedido_e_nome(self, id_mesa: int, numero_pedido: int, nome_mesa: str, conn=None) -> None:
        sql = "UPDATE tb_mesa SET NUMERO_PEDIDO = %s, NOME_MESA = %s WHERE ID_MESA = %s"
        params = (numero_pedido, nome_mesa, id_mesa)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def atualizar_pedido_por_numero_mesa(self, numero_mesa: str, numero_pedido: int, conn=None) -> None:
        """CORRIGIDO (24/08/2026): o view original (abreConsumoMesa) usava
        `.where(m.NUMERO_MESA == X and m.MESA_FECHADA == 0)` — `and` do Python
        entre duas expressões SQLAlchemy sempre avalia para a segunda, então o
        WHERE real virava só `MESA_FECHADA = 0`, atualizando TODAS as mesas
        abertas de uma vez (não só a mesa alvo). Isso corrompia NUMERO_PEDIDO
        de outras mesas abertas, que passavam a fechar junto quando esse
        pedido era concluído em concluiPagamento(). Reportado e confirmado em
        produção — corrigido para filtrar pela mesa certa."""
        sql = "UPDATE tb_mesa SET NUMERO_PEDIDO = %s WHERE NUMERO_MESA = %s AND MESA_FECHADA = 0"
        params = (numero_pedido, numero_mesa)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def atualizar_fechada_por_pedido(self, numero_pedido: int, conn=None) -> None:
        sql = "UPDATE tb_mesa SET MESA_FECHADA = 1 WHERE NUMERO_PEDIDO = %s"
        params = (numero_pedido,)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def deletar_aberta_por_numero_mesa(self, numero_mesa: str, conn=None) -> None:
        """CORRIGIDO (24/08/2026): mesmo bug de `and` do Python descrito acima,
        no view original (cancelaAberturaMesa) — o DELETE também ignorava
        NUMERO_MESA e apagava TODAS as mesas com MESA_FECHADA = 0. Corrigido
        para apagar só a mesa alvo."""
        sql = "DELETE FROM tb_mesa WHERE NUMERO_MESA = %s AND MESA_FECHADA = 0"
        params = (numero_mesa,)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)
