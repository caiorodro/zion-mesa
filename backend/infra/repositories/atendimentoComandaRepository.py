"""Acesso a dados da tabela tb_atendimento_comanda."""

from types import SimpleNamespace
from typing import List

from infra import db


class AtendimentoComandaRepository:
    def inserir(
        self, id_produto, qtde, preco, numero_comanda, fechado, data_hora, id_tributo,
        mesa, obs_item, impressao, agrupador, impressao_preconta, desconto, adicional,
        descricao_produto, qtde_impressao, nome_mesa, conn=None
    ) -> int:
        sql = (
            "INSERT INTO tb_atendimento_comanda "
            "(ID_ATENDIMENTO, NUMERO_COMANDA_ATENDIMENTO, ID_PRODUTO, QTDE, PRECO, NUMERO_COMANDA, "
            "FECHADO, DATA_HORA, ID_TRIBUTO, MESA, OBS_ITEM, IMPRESSAO, AGRUPADOR, IMPRESSAO_PRECONTA, "
            "DESCONTO, ADICIONAL, DESCRICAO_PRODUTO, QTDE_IMPRESSAO, ID_ATENDIMENTO_LOCAL, ID_TERMINAL, "
            "NOME_MESA) VALUES (0, 0, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0, 0, %s)"
        )
        params = (
            id_produto, qtde, preco, numero_comanda, fechado, data_hora, id_tributo, mesa,
            obs_item, impressao, agrupador, impressao_preconta, desconto, adicional,
            descricao_produto, qtde_impressao, nome_mesa
        )

        if conn is not None:
            return db.execute_in(conn, sql, params)
        return db.execute(sql, params)

    def listar_numero_data_por_comanda(self, numero_comanda: int, conn=None) -> List[SimpleNamespace]:
        sql = (
            "SELECT NUMERO_COMANDA, DATA_HORA FROM tb_atendimento_comanda "
            "WHERE NUMERO_COMANDA = %s ORDER BY ID_ATENDIMENTO"
        )
        params = (numero_comanda,)

        if conn is not None:
            return db.query_all_in(conn, sql, params, map_cls=SimpleNamespace)
        return db.query_all(sql, params, map_cls=SimpleNamespace)

    def listar_datas_por_comanda(self, numero_comanda: int) -> List[SimpleNamespace]:
        """ID_PRODUTO/QTDE/DATA_HORA de cada lançamento da comanda, na ordem
        em que foram gravados — usado por pedidoMesa.getPedido() para mostrar
        quando cada item de tb_item_pedido foi lançado (tb_item_pedido não
        tem data/hora própria)."""
        sql = (
            "SELECT ID_ATENDIMENTO, ID_PRODUTO, QTDE, DATA_HORA FROM tb_atendimento_comanda "
            "WHERE NUMERO_COMANDA = %s ORDER BY ID_ATENDIMENTO"
        )
        return db.query_all(sql, (numero_comanda,), map_cls=SimpleNamespace)

    def listar_por_comanda(self, numero_comanda: int) -> List[SimpleNamespace]:
        sql = (
            "SELECT ID_ATENDIMENTO, QTDE, DESCRICAO_PRODUTO FROM tb_atendimento_comanda "
            "WHERE NUMERO_COMANDA = %s"
        )
        return db.query_all(sql, (numero_comanda,), map_cls=SimpleNamespace)

    def atualizar_adicional_desconto(self, numero_comanda: int, adicional, desconto, conn=None) -> None:
        sql = "UPDATE tb_atendimento_comanda SET ADICIONAL = %s, DESCONTO = %s WHERE NUMERO_COMANDA = %s"
        params = (adicional, desconto, numero_comanda)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def atualizar_impressao_preconta(self, numero_comanda: int, adicional, desconto, conn=None) -> None:
        sql = (
            "UPDATE tb_atendimento_comanda SET IMPRESSAO_PRECONTA = 1, ADICIONAL = %s, DESCONTO = %s "
            "WHERE NUMERO_COMANDA = %s"
        )
        params = (adicional, desconto, numero_comanda)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def buscar_comanda_do_atendimento(self, id_atendimento: int) -> SimpleNamespace:
        """Mesmo comportamento do código anterior: levanta erro se o
        ID_ATENDIMENTO não existir (não engole o erro)."""
        sql = "SELECT NUMERO_COMANDA FROM tb_atendimento_comanda WHERE ID_ATENDIMENTO = %s"
        row = db.query_one(sql, (id_atendimento,))
        return SimpleNamespace(**row)

    def atualizar_impressao_em_lote(self, ids_atendimento: List[int], adicional, desconto, mesa, nome_mesa) -> None:
        if not ids_atendimento:
            return

        placeholders = ", ".join(["%s"] * len(ids_atendimento))
        sql = (
            "UPDATE tb_atendimento_comanda SET IMPRESSAO = 1, QTDE_IMPRESSAO = 1, ADICIONAL = %s, "
            f"DESCONTO = %s, MESA = %s, NOME_MESA = %s WHERE ID_ATENDIMENTO IN ({placeholders})"
        )
        params = (adicional, desconto, mesa, nome_mesa, *ids_atendimento)
        db.execute(sql, params)

    def registrar_envio_cozinha_em_lote(self, ids_atendimento: List[int], adicional, desconto, mesa, nome_mesa) -> None:
        """Como atualizar_impressao_em_lote, mas sem IMPRESSAO = 1 (o
        terminal já imprimiu) — fica no mesmo estado que o serviço de
        impressão deixa depois de imprimir (QTDE_IMPRESSAO = 0)."""
        if not ids_atendimento:
            return

        placeholders = ", ".join(["%s"] * len(ids_atendimento))
        sql = (
            "UPDATE tb_atendimento_comanda SET QTDE_IMPRESSAO = 0, ADICIONAL = %s, "
            f"DESCONTO = %s, MESA = %s, NOME_MESA = %s WHERE ID_ATENDIMENTO IN ({placeholders})"
        )
        params = (adicional, desconto, mesa, nome_mesa, *ids_atendimento)
        db.execute(sql, params)

    def listar_nao_impressos_por_comanda(self, numero_comanda: int) -> List[SimpleNamespace]:
        """ID_ATENDIMENTO/ID_PRODUTO ainda não marcados como impressos — usado
        por pedidoMesa.enviaPedidoCozinha() para casar os NUMERO_ITEM de
        tb_item_pedido (o que a tela de cozinha lista hoje) com o
        ID_ATENDIMENTO correspondente em tb_atendimento_comanda (que é quem
        de fato guarda o controle de impressão/mesa)."""
        sql = (
            "SELECT ID_ATENDIMENTO, ID_PRODUTO FROM tb_atendimento_comanda "
            "WHERE NUMERO_COMANDA = %s AND (IMPRESSAO IS NULL OR IMPRESSAO = 0) "
            "ORDER BY ID_ATENDIMENTO"
        )
        return db.query_all(sql, (numero_comanda,), map_cls=SimpleNamespace)

    def buscar_itens_para_cozinha(self, numero_pedido: int) -> List[SimpleNamespace]:
        sql = (
            "SELECT ip.NUMERO_ITEM AS ID_ATENDIMENTO, pr.DESCRICAO_PRODUTO AS DESCRICAO_PRODUTO "
            "FROM tb_item_pedido ip INNER JOIN tb_produto pr ON ip.ID_PRODUTO = pr.ID_PRODUTO "
            "WHERE ip.NUMERO_PEDIDO = %s"
        )
        return db.query_all(sql, (numero_pedido,), map_cls=SimpleNamespace)
