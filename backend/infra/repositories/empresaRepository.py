"""Acesso a dados da tabela tb_empresa."""

from types import SimpleNamespace
from typing import List, Optional

from infra import db
from base.mapTable import mapEmpresa

_COLUNAS_COMPLETAS = (
    "ID_EMPRESA, NOME_FANTASIA, RAZAO_SOCIAL, CNPJ, NUMERO_NFCE, SERIE_NFCE, ENDERECO, TELEFONE, "
    "CLIENT_ID_IFOOD, CLIENT_SECRET_IFOOD, GRANT_TYPE_IFOOD, MERCHANT_ID_IFOOD, MAQUINA_IMPRESSAO, "
    "EMAIL_LOGIN_ZE, SENHA_LOGIN_ZE, VIAS_IMPRESSAO, IE, BAIRRO, CEP, CIDADE, UF, SERIAL_PROTOCOLO, "
    "CODIGO_MUNICIPIO_IBGE, CRT, FATURAR_TAXA_ENTREGA, SEM_IMPRESSAO_PEDIDO"
)


class EmpresaRepository:
    def listar_ifood(self, conn=None) -> List[SimpleNamespace]:
        """ID_EMPRESA/NOME_FANTASIA/CNPJ de todas as empresas — usado por
        empresa.getEmpresasIFood()."""
        sql = "SELECT ID_EMPRESA, NOME_FANTASIA, CNPJ FROM tb_empresa"

        if conn is not None:
            return db.query_all_in(conn, sql, map_cls=SimpleNamespace)
        return db.query_all(sql, map_cls=SimpleNamespace)

    def buscar_hora_inicial(self) -> Optional[SimpleNamespace]:
        """HORA_INICIAL não faz parte de mapEmpresa (base/mapTable.py) nem da
        Table('tb_empresa', ...) original em base/qModel.py — a coluna existe
        de fato em tb_empresa (confirmado via DESCRIBE), só nunca foi mapeada
        no SQLAlchemy. Usado por Caixa.get_Inconsistencias_Caixa()."""
        sql = "SELECT HORA_INICIAL FROM tb_empresa LIMIT 1"
        return db.query_one(sql, map_cls=SimpleNamespace)

    def buscar_id_serie(self, conn=None) -> Optional[SimpleNamespace]:
        """ID_EMPRESA/SERIE_NFCE da (única, na prática) empresa cadastrada —
        usado por pedidoMesa.concluiPagamento()/emiteNFCe()."""
        sql = "SELECT ID_EMPRESA, SERIE_NFCE FROM tb_empresa LIMIT 1"

        if conn is not None:
            return db.query_one_in(conn, sql, map_cls=SimpleNamespace)
        return db.query_one(sql, map_cls=SimpleNamespace)

    def atualizar_merchant_id_ifood(self, id_empresa: int, merchant_id: str) -> None:
        db.execute("UPDATE tb_empresa SET MERCHANT_ID_IFOOD = %s WHERE ID_EMPRESA = %s", (merchant_id, id_empresa))

    def atualizar_login_ze(self, email: str, senha: str) -> None:
        """Sem WHERE — igual ao comportamento original (Config assume uma
        única empresa cadastrada na prática)."""
        db.execute("UPDATE tb_empresa SET EMAIL_LOGIN_ZE = %s, SENHA_LOGIN_ZE = %s", (email, senha))

    def buscar_padrao(self, conn=None) -> Optional[mapEmpresa]:
        """Linha completa da (única, na prática) empresa cadastrada — usado por
        cupomFiscal.getPDF() e por telas de fechamento/NFC-e. Equivale ao
        `ctx.session.query(e).first()` original."""
        sql = f"SELECT {_COLUNAS_COMPLETAS} FROM tb_empresa LIMIT 1"

        if conn is not None:
            return db.query_one_in(conn, sql, map_cls=mapEmpresa)
        return db.query_one(sql, map_cls=mapEmpresa)
