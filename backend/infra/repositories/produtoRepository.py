"""Acesso a dados da tabela tb_produto."""

from types import SimpleNamespace
from typing import List, Optional

from infra import db


class ProdutoRepository:
    def existe(self, id_produto: int, conn=None) -> bool:
        sql = "SELECT ID_PRODUTO FROM tb_produto WHERE ID_PRODUTO = %s LIMIT 1"
        params = (id_produto,)

        if conn is not None:
            return db.query_one_in(conn, sql, params) is not None
        return db.query_one(sql, params) is not None

    def buscar_codigo_tributo(self, id_produto: int, conn=None) -> Optional[SimpleNamespace]:
        """ID_PRODUTO/CODIGO_PRODUTO/ID_TRIBUTO/DESCRICAO_PRODUTO — usado por
        pedidoMesa.postPedidoGarcom()/addItem()."""
        sql = (
            "SELECT ID_PRODUTO, CODIGO_PRODUTO, ID_TRIBUTO, DESCRICAO_PRODUTO "
            "FROM tb_produto WHERE ID_PRODUTO = %s"
        )
        params = (id_produto,)

        if conn is not None:
            return db.query_one_in(conn, sql, params, map_cls=SimpleNamespace)
        return db.query_one(sql, params, map_cls=SimpleNamespace)

    def descricao_por_id(self, id_produto: int) -> str:
        """Usado por cupomFiscal._getDescricaoitem(). Mesmo comportamento do
        código anterior: levanta erro se o produto não existir (não engole o
        erro)."""
        sql = "SELECT DESCRICAO_PRODUTO FROM tb_produto WHERE ID_PRODUTO = %s"
        return db.query_one(sql, (id_produto,))["DESCRICAO_PRODUTO"]

    def listar_ativos(self, nome: str = "", limite: Optional[int] = 30) -> List[SimpleNamespace]:
        """ID_PRODUTO/DESCRICAO_PRODUTO/PRECO_BALCAO/ID_TRIBUTO de produtos ativos
        com preço > 0, ordenado por descrição. Sem `nome`, limita a `limite`
        (comportamento original de produto.list()/get_items_for_whatsapp()); com
        `nome`, sem limite."""
        sql = (
            "SELECT ID_PRODUTO, DESCRICAO_PRODUTO, PRECO_BALCAO, ID_TRIBUTO FROM tb_produto "
            "WHERE PRECO_BALCAO > 0.00 AND PRODUTO_ATIVO = 1"
        )
        params: list = []

        if nome:
            sql += " AND DESCRICAO_PRODUTO LIKE %s"
            params.append(f"%{nome}%")

        sql += " ORDER BY DESCRICAO_PRODUTO, PRODUTO_ATIVO"

        if not nome and limite is not None:
            sql += " LIMIT %s"
            params.append(limite)

        return db.query_all(sql, tuple(params), map_cls=SimpleNamespace)

    def buscar_resumo_por_id(self, id_produto: int) -> Optional[SimpleNamespace]:
        """ID_PRODUTO/DESCRICAO_PRODUTO/PRECO_BALCAO/PRODUTO_ATIVO/ID_TRIBUTO —
        usado por produto.get_Produto()."""
        sql = (
            "SELECT ID_PRODUTO, DESCRICAO_PRODUTO, PRECO_BALCAO, PRODUTO_ATIVO, ID_TRIBUTO "
            "FROM tb_produto WHERE ID_PRODUTO = %s"
        )
        return db.query_one(sql, (id_produto,), map_cls=SimpleNamespace)

    def preco_balcao_por_id(self, id_produto: int) -> Optional[SimpleNamespace]:
        sql = "SELECT ID_PRODUTO, PRECO_BALCAO FROM tb_produto WHERE ID_PRODUTO = %s"
        return db.query_one(sql, (id_produto,), map_cls=SimpleNamespace)

    def buscar_ativo_por_codigo_pdv(self, codigo: str) -> Optional[SimpleNamespace]:
        sql = (
            "SELECT ID_PRODUTO, DESCRICAO_PRODUTO, PRECO_BALCAO, ID_TRIBUTO "
            "FROM tb_produto WHERE CODIGO_PRODUTO_PDV = %s AND PRECO_BALCAO > 0.00 AND PRODUTO_ATIVO = 1"
        )
        return db.query_one(sql, (codigo,), map_cls=SimpleNamespace)

    def buscar_ativo_por_codigo(self, codigo: str) -> Optional[SimpleNamespace]:
        sql = (
            "SELECT ID_PRODUTO, DESCRICAO_PRODUTO, PRECO_BALCAO, ID_TRIBUTO "
            "FROM tb_produto WHERE CODIGO_PRODUTO = %s AND PRECO_BALCAO > 0.00 AND PRODUTO_ATIVO = 1"
        )
        return db.query_one(sql, (codigo,), map_cls=SimpleNamespace)

    def listar_para_combo(self) -> List[SimpleNamespace]:
        """ID_PRODUTO/CODIGO_PRODUTO/CODIGO_PRODUTO_PDV/DESCRICAO_PRODUTO de
        produtos ativos com preço > 0 — usado por produto.get_Lista_de_Produtos()."""
        sql = (
            "SELECT ID_PRODUTO, CODIGO_PRODUTO, CODIGO_PRODUTO_PDV, DESCRICAO_PRODUTO FROM tb_produto "
            "WHERE PRECO_BALCAO > 0.00 AND PRODUTO_ATIVO = 1 ORDER BY DESCRICAO_PRODUTO"
        )
        return db.query_all(sql, map_cls=SimpleNamespace)
