"""Acesso a dados da tabela tb_pedido_nfe."""

from typing import List

from infra import db
from base.mapTable import mapPedidoNFe

_COLUNAS = (
    "ID_PEDIDO_NFE, NUMERO_PEDIDO, XML_NOTA, RESPOSTA_SEFAZ, NUMERO_NF, SERIE_NF, CHAVE_ACESSO_NF, "
    "PROTOCOLO_AUTORIZACAO, PROCESSADO, ASSINATURA_NFCE, DATA_AUTORIZACAO_NFCE, CHAVE_PEDIDO, "
    "XML_DEVOLUCAO, NUMERO_NF_DEVOLUCAO, GERAR_DANFE, ID_EMPRESA, CHAVE_NF_DEVOLUCAO, "
    "ID_PEDIDO_NFE_LOCAL, ID_TERMINAL"
)


class PedidoNFeRepository:
    def listar_por_pedido_e_status(self, numero_pedido: int, processado: int, conn=None) -> List[mapPedidoNFe]:
        """Usado por cupomFiscal.getPDF() e pedidoMesa.emiteNFCe() para achar
        NFC-e de um pedido num status específico."""
        sql = f"SELECT {_COLUNAS} FROM tb_pedido_nfe WHERE NUMERO_PEDIDO = %s AND PROCESSADO = %s"
        params = (numero_pedido, processado)

        if conn is not None:
            return db.query_all_in(conn, sql, params, map_cls=mapPedidoNFe)
        return db.query_all(sql, params, map_cls=mapPedidoNFe)

    def listar_por_pedido_e_status_in(self, numero_pedido: int, status: tuple) -> List[mapPedidoNFe]:
        """Usado por pedidoMesa.checaEmissaoNFCe() — PROCESSADO IN (10, 2)."""
        placeholders = ", ".join(["%s"] * len(status))
        sql = f"SELECT {_COLUNAS} FROM tb_pedido_nfe WHERE NUMERO_PEDIDO = %s AND PROCESSADO IN ({placeholders})"
        return db.query_all(sql, (numero_pedido, *status), map_cls=mapPedidoNFe)

    def inserir(
        self, numero_pedido, serie_nf, processado, id_empresa, id_terminal,
        numero_nf=0, chave_acesso_nf='', protocolo_autorizacao='',
        assinatura_nfce='', xml_nota='', conn=None
    ) -> int:
        # numero_nf/chave_acesso_nf/protocolo_autorizacao/assinatura_nfce/
        # xml_nota: preenchidos pelo fluxo de emissão via Zeus
        # (pedidoMesa.finalizaNFCe_V2(), PROCESSADO=10 — nota já autorizada
        # de verdade). O fluxo antigo (concluiPagamento()/emiteNFCe(),
        # PROCESSADO=1/0) continua chamando sem esses parâmetros, gravando
        # placeholder vazio igual sempre fez.
        sql = (
            "INSERT INTO tb_pedido_nfe "
            "(ID_PEDIDO_NFE, NUMERO_PEDIDO, XML_NOTA, RESPOSTA_SEFAZ, NUMERO_NF, SERIE_NF, "
            "CHAVE_ACESSO_NF, PROTOCOLO_AUTORIZACAO, PROCESSADO, ASSINATURA_NFCE, "
            "DATA_AUTORIZACAO_NFCE, CHAVE_PEDIDO, XML_DEVOLUCAO, NUMERO_NF_DEVOLUCAO, GERAR_DANFE, "
            "ID_EMPRESA, CHAVE_NF_DEVOLUCAO, ID_PEDIDO_NFE_LOCAL, ID_TERMINAL) "
            "VALUES (0, %s, %s, '', %s, %s, %s, %s, %s, %s, '', '', '', 0, 0, %s, '', 0, %s)"
        )
        params = (
            numero_pedido, xml_nota, numero_nf, serie_nf, chave_acesso_nf,
            protocolo_autorizacao, processado, assinatura_nfce, id_empresa, id_terminal,
        )

        if conn is not None:
            return db.execute_in(conn, sql, params)
        return db.execute(sql, params)
