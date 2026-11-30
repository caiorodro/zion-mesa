"""Acesso a dados da tabela tb_endereco_cliente."""

from types import SimpleNamespace
from typing import List, Optional

from infra import db

_COLUNAS_COMPLETAS = (
    "ID_ENDERECO, ID_CLIENTE, ENDERECO, NUMERO_ENDERECO, COMPLEMENTO_ENDERECO, BAIRRO, CEP, "
    "MUNICIPIO, UF, ID_EMPRESA, LATITUDE, LONGITUDE"
)


class EnderecoClienteRepository:
    def buscar_por_cliente(self, id_cliente: int, filtro: str, limite: int = 20) -> List[SimpleNamespace]:
        """Usado por Cliente.buscaEndereco() — sempre aplica o LIKE em ENDERECO
        (mesmo com `filtro` vazio, vira `LIKE '%%'`), igual ao comportamento
        original."""
        sql = (
            "SELECT ID_ENDERECO, ENDERECO, NUMERO_ENDERECO, COMPLEMENTO_ENDERECO, BAIRRO, CEP, "
            "MUNICIPIO, UF FROM tb_endereco_cliente WHERE ID_CLIENTE = %s AND ENDERECO LIKE %s LIMIT %s"
        )
        return db.query_all(sql, (id_cliente, f"%{filtro}%", limite), map_cls=SimpleNamespace)

    def buscar_resumo_por_id(self, id_endereco: int) -> Optional[SimpleNamespace]:
        sql = (
            "SELECT ID_ENDERECO, ENDERECO, NUMERO_ENDERECO, COMPLEMENTO_ENDERECO "
            "FROM tb_endereco_cliente WHERE ID_ENDERECO = %s"
        )
        return db.query_one(sql, (id_endereco,), map_cls=SimpleNamespace)

    def buscar_por_id(self, id_endereco: int, conn=None) -> Optional[SimpleNamespace]:
        """Linha completa (inclusive LATITUDE/LONGITUDE) — usado por
        pedidoMesa.postPedidoGarcom()/getPedidoZe()."""
        sql = f"SELECT {_COLUNAS_COMPLETAS} FROM tb_endereco_cliente WHERE ID_ENDERECO = %s"
        params = (id_endereco,)

        if conn is not None:
            return db.query_one_in(conn, sql, params, map_cls=SimpleNamespace)
        return db.query_one(sql, params, map_cls=SimpleNamespace)

    def buscar_primeiro_por_cliente(self, id_cliente: int, conn=None) -> Optional[SimpleNamespace]:
        sql = f"SELECT {_COLUNAS_COMPLETAS} FROM tb_endereco_cliente WHERE ID_CLIENTE = %s LIMIT 1"
        params = (id_cliente,)

        if conn is not None:
            return db.query_one_in(conn, sql, params, map_cls=SimpleNamespace)
        return db.query_one(sql, params, map_cls=SimpleNamespace)

    def listar_por_cliente(self, id_cliente: int) -> List[SimpleNamespace]:
        sql = f"SELECT {_COLUNAS_COMPLETAS} FROM tb_endereco_cliente WHERE ID_CLIENTE = %s"
        return db.query_all(sql, (id_cliente,), map_cls=SimpleNamespace)

    def inserir(self, id_cliente: int, endereco, conn=None) -> int:
        sql = (
            "INSERT INTO tb_endereco_cliente "
            "(ID_ENDERECO, ID_CLIENTE, ENDERECO, NUMERO_ENDERECO, COMPLEMENTO_ENDERECO, BAIRRO, CEP, "
            "MUNICIPIO, UF, ID_EMPRESA, LATITUDE, LONGITUDE) "
            "VALUES (0, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
        )
        params = (
            id_cliente, endereco.ENDERECO, endereco.NUMERO_ENDERECO, endereco.COMPLEMENTO_ENDERECO,
            endereco.BAIRRO, endereco.CEP, endereco.MUNICIPIO, endereco.UF, endereco.ID_EMPRESA,
            endereco.LATITUDE, endereco.LONGITUDE
        )

        if conn is not None:
            return db.execute_in(conn, sql, params)
        return db.execute(sql, params)

    def atualizar(self, id_endereco: int, id_cliente: int, endereco) -> None:
        sql = (
            "UPDATE tb_endereco_cliente SET ID_CLIENTE = %s, ENDERECO = %s, NUMERO_ENDERECO = %s, "
            "COMPLEMENTO_ENDERECO = %s, BAIRRO = %s, CEP = %s, MUNICIPIO = %s, UF = %s, "
            "ID_EMPRESA = %s, LATITUDE = %s, LONGITUDE = %s WHERE ID_ENDERECO = %s"
        )
        db.execute(sql, (
            id_cliente, endereco.ENDERECO, endereco.NUMERO_ENDERECO, endereco.COMPLEMENTO_ENDERECO,
            endereco.BAIRRO, endereco.CEP, endereco.MUNICIPIO, endereco.UF, endereco.ID_EMPRESA,
            endereco.LATITUDE, endereco.LONGITUDE, id_endereco
        ))
