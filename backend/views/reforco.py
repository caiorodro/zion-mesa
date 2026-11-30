"""Reforço de caixa -- mesmas regras do Zion Delivery (backend/views/
reforco.py), com o SQL nos repositórios como no resto deste backend."""

from datetime import datetime
from typing import List

from infra.repositories.aberturaCaixaRepository import AberturaCaixaRepository
from infra.repositories.reforcoRepository import ReforcoRepository

from models.filtroReforco import filtroReforco
from models.listaReforco import listaReforco
from models.reforco import reforco


class Reforco:
    def __init__(self):
        self._reforcos = ReforcoRepository()
        self._aberturas = AberturaCaixaRepository()

    async def listReforco(self, filtro: filtroReforco) -> List[listaReforco]:
        data = datetime.strptime(filtro.DATA_REFORCO, '%d/%m/%Y')

        return [
            listaReforco(
                ID_REFORCO=item['ID_REFORCO'],
                DATA_REFORCO=datetime.strftime(item['DATA_REFORCO'], '%d/%m/%Y %H:%M') if item['DATA_REFORCO'] else '',
                DESCRICAO_REFORCO=item['DESCRICAO_REFORCO'] or '',
                USUARIO=item['NOME_USUARIO'] or '',
                VALOR_REFORCO=float(item['VALOR_REFORCO']) if item['VALOR_REFORCO'] is not None else 0.00,
                ID_REFORCO_LOCAL=item['ID_REFORCO_LOCAL'] or 0,
                ID_TERMINAL=item['ID_TERMINAL'] or 0,
                ID_ABERTURA=item['ID_ABERTURA'],
            )
            for item in self._reforcos.listar_por_abertura_desde(filtro.ID_CAIXA, data)
        ]

    async def gravaReforco(self, dados: reforco) -> bool:
        abertura = self._aberturas.buscar_por_id_com_usuario(dados.ID_ABERTURA)
        id_usuario = abertura.ID_USUARIO if abertura else 0

        self._reforcos.inserir(
            datetime.strptime(dados.DATA_REFORCO, '%d/%m/%Y %H:%M'),
            dados.DESCRICAO_REFORCO,
            id_usuario,
            dados.VALOR_REFORCO,
            dados.ID_REFORCO_LOCAL,
            dados.ID_TERMINAL,
            dados.ID_ABERTURA,
        )

        return True
