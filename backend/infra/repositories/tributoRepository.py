"""Acesso a dados da tabela tb_tributo."""

from types import SimpleNamespace
from typing import List, Optional

from infra import db
from base.mapTable import mapTributo

_COLUNAS = (
    "ID_TRIBUTO, NCM, UF_DESTINO, CFOP, CST, ALIQ_ICMS, ALIQ_INTERNA_ICMS, "
    "MODO_BASE_CALCULO_ICMS_ST, IVA, CST_IPI, ALIQ_IPI, CST_PIS, ALIQ_PIS, CST_COFINS, "
    "ALIQ_COFINS, NOME_OPERACAO, CEST, PERCENTUAL_RED_BASE_ICMS, CODIGO_GENERO, ID_EMPRESA, "
    "PERCENTUAL_FCP"
)


class TributoRepository:
    def listar_todos(self) -> List[SimpleNamespace]:
        sql = "SELECT ID_TRIBUTO, NOME_OPERACAO FROM tb_tributo"
        return db.query_all(sql, map_cls=SimpleNamespace)

    def buscar_por_id(self, id_tributo: int) -> Optional[mapTributo]:
        """Usado por pedidoMesa.getNFCe() (emissão de NFC-e via Zeus) pra
        pegar a tributação completa de cada item."""
        sql = f"SELECT {_COLUNAS} FROM tb_tributo WHERE ID_TRIBUTO = %s"
        return db.query_one(sql, (id_tributo,), map_cls=mapTributo)
