"""Acesso a dados da tabela tb_transporte."""

from types import SimpleNamespace
from typing import List, Optional

from infra import db

_COLUNAS = "ID_TRANSPORTE, NOME_TRANSPORTE, CNPJ, IE, ENDERECO, CIDADE, UF, PLACA, EMAIL"


class TransporteRepository:
    def buscar_primeiro(self) -> Optional[SimpleNamespace]:
        sql = f"SELECT {_COLUNAS} FROM tb_transporte LIMIT 1"
        return db.query_one(sql, map_cls=SimpleNamespace)

    def buscar_por_nome(self, filtro: str, limite: int, sempre_filtrar: bool = False) -> List[SimpleNamespace]:
        """`sempre_filtrar=True` replica buscaTransporte() do view original, que
        sempre aplica o LIKE (mesmo com filtro vazio, vira `LIKE '%%'` — exclui
        linhas com NOME_TRANSPORTE nulo). Com `sempre_filtrar=False` (padrão,
        usado por listaTransporte()), o LIKE só é aplicado quando há filtro."""
        sql = f"SELECT {_COLUNAS} FROM tb_transporte"
        params: list = []

        if filtro or sempre_filtrar:
            sql += " WHERE NOME_TRANSPORTE LIKE %s"
            params.append(f"%{filtro}%")

        sql += " LIMIT %s"
        params.append(limite)

        return db.query_all(sql, tuple(params), map_cls=SimpleNamespace)

    def buscar_por_id(self, id_transporte: int) -> Optional[SimpleNamespace]:
        sql = f"SELECT {_COLUNAS} FROM tb_transporte WHERE ID_TRANSPORTE = %s"
        return db.query_one(sql, (id_transporte,), map_cls=SimpleNamespace)

    def inserir(self, dados) -> int:
        sql = (
            "INSERT INTO tb_transporte "
            "(ID_TRANSPORTE, NOME_TRANSPORTE, CNPJ, IE, ENDERECO, CIDADE, UF, PLACA, EMAIL) "
            "VALUES (0, %s, %s, %s, %s, %s, %s, %s, %s)"
        )
        return db.execute(sql, (
            dados.NOME_TRANSPORTE, dados.CNPJ, dados.IE, dados.ENDERECO,
            dados.CIDADE, dados.UF, dados.PLACA, dados.EMAIL
        ))

    def atualizar(self, id_transporte: int, dados) -> None:
        sql = (
            "UPDATE tb_transporte SET NOME_TRANSPORTE = %s, CNPJ = %s, IE = %s, "
            "ENDERECO = %s, CIDADE = %s, UF = %s, PLACA = %s, EMAIL = %s "
            "WHERE ID_TRANSPORTE = %s"
        )
        db.execute(sql, (
            dados.NOME_TRANSPORTE, dados.CNPJ, dados.IE, dados.ENDERECO,
            dados.CIDADE, dados.UF, dados.PLACA, dados.EMAIL, id_transporte
        ))
