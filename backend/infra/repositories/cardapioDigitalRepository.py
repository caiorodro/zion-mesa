"""Acesso a dados da tabela tb_cardapio_digital (cardápio digital / QR code de mesa)."""

from types import SimpleNamespace
from typing import List, Optional

from infra import db


class CardapioDigitalRepository:
    def preco_por_produto(self, id_produto: int) -> Optional[SimpleNamespace]:
        """PRECO cadastrado no cardápio digital para o produto, se houver —
        usado por produto.getPrecoProduto() como prioridade sobre PRECO_BALCAO."""
        sql = "SELECT PRECO FROM tb_cardapio_digital WHERE ID_PRODUTO = %s"
        return db.query_one(sql, (id_produto,), map_cls=SimpleNamespace)

    def listar_com_opcionais(self) -> List[dict]:
        """Uma linha por (produto do cardápio × opcional do produto) — usado por
        produto.get_lista_produtos_cardapio_digital() para montar a árvore
        produto->opcionais. INNER JOIN com tb_produto (só produtos existentes) e
        LEFT JOIN com tb_produto_opcional (produto pode não ter opcional)."""
        sql = (
            "SELECT "
            "cd.ID_PRODUTO AS ID_PRODUTO, "
            "pr.DESCRICAO_PRODUTO AS DESCRICAO_PRODUTO, "
            "cd.DESCRICAO_CARDAPIO AS DESCRICAO_CARDAPIO, "
            "pr.ID_TRIBUTO AS ID_TRIBUTO, "
            "cd.PRECO AS PRECO, "
            "cd.FOTO_PRODUTO AS FOTO_PRODUTO, "
            "po.ID_OPCIONAL AS ID_OPCIONAL, "
            "po.DESCRICAO_OPCIONAL AS DESCRICAO_OPCIONAL, "
            "po.VALOR_OPCIONAL AS VALOR_OPCIONAL, "
            "po.FOTO_PRODUTO AS FOTO_OPCIONAL, "
            "po.ARQUIVO_FOTO AS ARQUIVO_FOTO "
            "FROM tb_cardapio_digital cd "
            "INNER JOIN tb_produto pr ON cd.ID_PRODUTO = pr.ID_PRODUTO "
            "LEFT JOIN tb_produto_opcional po ON cd.ID_PRODUTO = po.ID_PRODUTO "
            "WHERE cd.PRECO > 0.00 "
            "ORDER BY pr.DESCRICAO_PRODUTO"
        )
        return db.query_all(sql)
