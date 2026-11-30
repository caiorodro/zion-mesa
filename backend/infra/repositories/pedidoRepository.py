"""Acesso a dados da tabela tb_pedido.

Métodos vão sendo adicionados aqui conforme cada view é migrada; a cobertura
completa (criação de pedido, itens, status, etc.) acontece na migração de
views/pedido.py.
"""

from types import SimpleNamespace
from typing import List, Optional

from infra import db
from base.mapTable import mapPedido

_COLUNAS_COMPLETAS = (
    "NUMERO_PEDIDO, DATA_HORA, DATA_ENTREGA, DATA_HORA_AGENDA, TEMPO_ENTREGA, TEMPO_RETIRADA_LOJA, "
    "TEMPO_MOTOBOY_CAMINHO, ID_CLIENTE, ID_ENDERECO, CPF, IE, NOME_CLIENTE, ENDERECO_CLIENTE, "
    "BAIRRO_CLIENTE, TELEFONE_CLIENTE, LATITUDE, LONGITUDE, ORIGEM, ID_CAIXA, STATUS_PEDIDO, "
    "NUMERO_PESSOAS, NUMERO_VENDA, TIPO_ADICIONAL, TOTAL_PRODUTOS, TROCO, DESCONTO, ADICIONAL, "
    "TAXA_ENTREGA, TOTAL_PEDIDO, MOTIVO_DEVOLUCAO, ID_TRANSPORTE, INFO_ADICIONAL, "
    "NUMERO_PEDIDO_ZE_DELIVERY, NUMERO_PEDIDO_DELIVERY, NUMERO_PEDIDO_LALAMOVE, NUMERO_PEDIDO_IFOOD, "
    "ID_PEDIDO_IFOOD, TIPO_PEDIDO_IFOOD, CODIGO_IDENTIFICACAO_IFOOD, ORDER_NUMBER_GOOMER, "
    "ID_PEDIDO_GOOMER, ORDER_NUMBER_WABIZ, INTERNAL_KEY_WABIZ, ORDER_NUMBER_RAPPI, "
    "REQUEST_ID_FATTORINO, INTERNAL_KEY_ZION, MOTIVO_CANCELAMENTO, COMENTARIOS_AVALIACAO, "
    "NOTA_AVALIACAO, ORDEM_ROTEIRO, TEMPO_ATENDIMENTO_ROBO, TEMPO_ENTREGA_PEDIDO, ID_PEDIDO_LOCAL, "
    "ID_TERMINAL"
)


class PedidoRepository:
    def buscar_cpf_por_numero(self, numero_pedido: int) -> Optional[SimpleNamespace]:
        sql = "SELECT CPF FROM tb_pedido WHERE NUMERO_PEDIDO = %s"
        return db.query_one(sql, (numero_pedido,), map_cls=SimpleNamespace)

    def buscar_por_numero(self, numero_pedido: int, conn=None) -> Optional[mapPedido]:
        """Linha completa — reaproveitada por praticamente todo lugar que
        precisa de "os dados do pedido" (mesmo padrão do Zion_PDV_Nativo:
        um único método de linha completa em vez de vários recortes de
        colunas por chamador)."""
        sql = f"SELECT {_COLUNAS_COMPLETAS} FROM tb_pedido WHERE NUMERO_PEDIDO = %s"
        params = (numero_pedido,)

        if conn is not None:
            return db.query_one_in(conn, sql, params, map_cls=mapPedido)
        return db.query_one(sql, params, map_cls=mapPedido)

    def listar_numeros_desde(self, data_inicio, status: int) -> List[SimpleNamespace]:
        sql = "SELECT NUMERO_PEDIDO FROM tb_pedido WHERE DATA_HORA >= %s AND STATUS_PEDIDO = %s"
        return db.query_all(sql, (data_inicio, status), map_cls=SimpleNamespace)

    def listar_por_numeros_e_origem(self, numeros: List[int], origem: str) -> List[mapPedido]:
        if not numeros:
            return []

        placeholders = ", ".join(["%s"] * len(numeros))
        sql = f"SELECT {_COLUNAS_COMPLETAS} FROM tb_pedido WHERE NUMERO_PEDIDO IN ({placeholders}) AND ORIGEM = %s"
        return db.query_all(sql, (*numeros, origem), map_cls=mapPedido)

    def proximo_numero_venda(self, id_caixa: int, origem: str, conn) -> int:
        """Próximo NUMERO_VENDA sequencial para o ID_CAIXA + ORIGEM
        informados (cada origem — Mesa, Balcão, iFood, Zé Delivery etc. —
        tem sua própria numeração dentro do caixa; mesma tb_pedido,
        compartilhada entre os backends).

        Precisa rodar dentro da mesma transação do INSERT do cabeçalho
        (`conn` obrigatório): o `FOR UPDATE` trava a leitura até o
        commit/rollback da transação, então duas gravações concorrentes no
        mesmo caixa — mesmo vindas de processos/serviços diferentes — não
        recebem o mesmo número (índice em ID_CAIXA, então o lock não varre a
        tabela inteira)."""
        sql = (
            "SELECT COALESCE(MAX(NUMERO_VENDA), 0) + 1 AS PROXIMO "
            "FROM tb_pedido WHERE ID_CAIXA = %s AND ORIGEM = %s FOR UPDATE"
        )
        row = db.query_one_in(conn, sql, (id_caixa, origem))
        return row["PROXIMO"]

    def inserir(self, campos: dict, conn=None) -> int:
        """INSERT completo de tb_pedido — usado por
        pedidoMesa.postPedidoGarcom()/abreConsumoMesa(). `campos` é um dict
        coluna->valor cobrindo todas as colunas (exceto NUMERO_PEDIDO, que é
        sempre 0/autoincrement)."""
        colunas = list(campos.keys())
        placeholders = ", ".join(["%s"] * len(colunas))
        sql = (
            f"INSERT INTO tb_pedido (NUMERO_PEDIDO, {', '.join(colunas)}) "
            f"VALUES (0, {placeholders})"
        )
        params = tuple(campos[c] for c in colunas)

        if conn is not None:
            return db.execute_in(conn, sql, params)
        return db.execute(sql, params)

    def atualizar_status(self, numero_pedido: int, status: int, conn=None) -> None:
        sql = "UPDATE tb_pedido SET STATUS_PEDIDO = %s WHERE NUMERO_PEDIDO = %s"
        params = (status, numero_pedido)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def atualizar_cpf(self, numero_pedido: int, cpf: str, conn=None) -> None:
        sql = "UPDATE tb_pedido SET CPF = %s WHERE NUMERO_PEDIDO = %s"
        params = (cpf, numero_pedido)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def atualizar_totais_produtos(self, numero_pedido: int, total_produtos, total_pedido, conn=None) -> None:
        """2 colunas — usado por pedidoMesa.postPedidoGarcom() ao atualizar um
        pedido de mesa já existente."""
        sql = "UPDATE tb_pedido SET TOTAL_PRODUTOS = %s, TOTAL_PEDIDO = %s WHERE NUMERO_PEDIDO = %s"
        params = (total_produtos, total_pedido, numero_pedido)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def atualizar_totais_com_troco(self, numero_pedido: int, total_produtos, total_pedido, troco, conn=None) -> None:
        """3 colunas — usado por pedidoMesa.recalculaTotaisPedido()."""
        sql = (
            "UPDATE tb_pedido SET TOTAL_PRODUTOS = %s, TOTAL_PEDIDO = %s, TROCO = %s "
            "WHERE NUMERO_PEDIDO = %s"
        )
        params = (total_produtos, total_pedido, troco, numero_pedido)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def atualizar_dados_edicao(
        self, numero_pedido, id_cliente, id_endereco, id_transporte, total_produtos,
        taxa_entrega, adicional, desconto, info_adicional, total_pedido, troco, tipo_adicional,
        conn=None
    ) -> None:
        """Usado por pedidoMesa.savePedido()."""
        sql = (
            "UPDATE tb_pedido SET ID_CLIENTE = %s, ID_ENDERECO = %s, ID_TRANSPORTE = %s, "
            "TOTAL_PRODUTOS = %s, TAXA_ENTREGA = %s, ADICIONAL = %s, DESCONTO = %s, "
            "INFO_ADICIONAL = %s, TOTAL_PEDIDO = %s, TROCO = %s, TIPO_ADICIONAL = %s "
            "WHERE NUMERO_PEDIDO = %s"
        )
        params = (
            id_cliente, id_endereco, id_transporte, total_produtos, taxa_entrega, adicional,
            desconto, info_adicional, total_pedido, troco, tipo_adicional, numero_pedido
        )

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def atualizar_totais_preconta(
        self, numero_pedido, total_produtos, adicional, numero_pessoas, total_pedido, conn=None
    ) -> None:
        """4 colunas, sem TROCO — usado por pedidoMesa.imprimePreContaServico()."""
        sql = (
            "UPDATE tb_pedido SET TOTAL_PRODUTOS = %s, ADICIONAL = %s, NUMERO_PESSOAS = %s, "
            "TOTAL_PEDIDO = %s WHERE NUMERO_PEDIDO = %s"
        )
        params = (total_produtos, adicional, numero_pessoas, total_pedido, numero_pedido)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def atualizar_fechamento_mesa(
        self, numero_pedido, total_produtos, adicional, numero_pessoas, total_pedido, troco, conn=None
    ) -> None:
        """Usado por pedidoMesa.gravaFechamentoMesa()."""
        sql = (
            "UPDATE tb_pedido SET TOTAL_PRODUTOS = %s, ADICIONAL = %s, NUMERO_PESSOAS = %s, "
            "TOTAL_PEDIDO = %s, TROCO = %s WHERE NUMERO_PEDIDO = %s"
        )
        params = (total_produtos, adicional, numero_pessoas, total_pedido, troco, numero_pedido)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)

    def somar_troco_desconto(self, id_caixa: int, forma_pagto: str) -> Optional[SimpleNamespace]:
        """SUM(TROCO)/SUM(DESCONTO) dos pedidos finalizados do caixa que tiveram
        pagamento na forma informada — usado por Caixa.get_Totais_Por_Forma_Pagto()."""
        sql = (
            "SELECT SUM(p.TROCO) AS TROCO, SUM(p.DESCONTO) AS DESCONTO "
            "FROM tb_pedido p INNER JOIN tb_pedido_pagamento pg ON p.NUMERO_PEDIDO = pg.NUMERO_PEDIDO "
            "WHERE p.STATUS_PEDIDO = 3 AND p.ID_CAIXA = %s AND pg.FORMA_PAGTO = %s"
        )
        return db.query_one(sql, (id_caixa, forma_pagto), map_cls=SimpleNamespace)

    def somar_troco_por_origem(self, id_caixa: int, origem: str) -> Optional[float]:
        """SUM(TROCO) dos pedidos finalizados do caixa numa origem — usado por
        Caixa.getResumoFechamentoPorOrigem() (impressão do fechamento)."""
        sql = (
            "SELECT SUM(TROCO) AS TROCO FROM tb_pedido "
            "WHERE STATUS_PEDIDO = 3 AND ID_CAIXA = %s AND ORIGEM = %s"
        )
        row = db.query_one(sql, (id_caixa, origem))
        troco = row["TROCO"] if row else None
        return float(troco) if troco is not None else None

    def contar_por_status(self, id_caixa: int) -> List[SimpleNamespace]:
        """STATUS_PEDIDO/NUMERO_DE_PEDIDOS agrupado — usado por
        Caixa.get_Inconsistencias_Caixa()."""
        sql = (
            "SELECT STATUS_PEDIDO, COUNT(NUMERO_PEDIDO) AS NUMERO_DE_PEDIDOS FROM tb_pedido "
            "WHERE ID_CAIXA = %s AND STATUS_PEDIDO = 3 GROUP BY STATUS_PEDIDO"
        )
        return db.query_all(sql, (id_caixa,), map_cls=SimpleNamespace)

    def listar_ids_caixa_finalizados_no_periodo(self, data_inicio, data_fim) -> List[int]:
        """IDs de caixa (distintos) com pedidos finalizados no período — usado
        por Caixa.get_Inconsistencias_Caixa() para detectar mais de um caixa
        aberto simultaneamente."""
        sql = (
            "SELECT DISTINCT ID_CAIXA FROM tb_pedido "
            "WHERE DATA_HORA >= %s AND DATA_HORA < %s AND STATUS_PEDIDO = 3"
        )
        rows = db.query_all(sql, (data_inicio, data_fim))
        return [row["ID_CAIXA"] for row in rows]

    def atualizar_caixa(self, numero_pedido: int, id_caixa: int, conn=None) -> None:
        sql = "UPDATE tb_pedido SET ID_CAIXA = %s WHERE NUMERO_PEDIDO = %s"
        params = (id_caixa, numero_pedido)

        if conn is not None:
            db.execute_in(conn, sql, params)
        else:
            db.execute(sql, params)
