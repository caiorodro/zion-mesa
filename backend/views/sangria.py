"""Sangria de caixa -- mesmas regras do Zion Delivery (backend/views/
sangria.py): lista as sangrias do caixa a partir da data de abertura e
só grava se houver dinheiro em caixa suficiente. Aqui o SQL fica nos
repositórios, como no resto deste backend."""

from datetime import datetime
from typing import List

from infra.repositories.aberturaCaixaRepository import AberturaCaixaRepository
from infra.repositories.pedidoPagamentoRepository import PedidoPagamentoRepository
from infra.repositories.reforcoRepository import ReforcoRepository
from infra.repositories.sangriaRepository import SangriaRepository

from models.filtroSangria import filtroSangria
from models.listaSangria import listaSangria
from models.sangria import sangria


class SemDinheiroNoCaixa(Exception):
    pass


class Sangria:
    def __init__(self):
        self._sangrias = SangriaRepository()
        self._reforcos = ReforcoRepository()
        self._aberturas = AberturaCaixaRepository()
        self._pagamentos = PedidoPagamentoRepository()

    async def listSangria(self, filtro: filtroSangria) -> List[listaSangria]:
        data = datetime.strptime(filtro.DATA_SANGRIA, '%d/%m/%Y')

        return [
            listaSangria(
                ID_SANGRIA=item['ID_SANGRIA'],
                DATA_SANGRIA=datetime.strftime(item['DATA_SANGRIA'], '%d/%m/%Y %H:%M') if item['DATA_SANGRIA'] else '',
                DESCRICAO_SANGRIA=item['DESCRICAO_SANGRIA'] or '',
                USUARIO=item['NOME_USUARIO'] or '',
                VALOR_SANGRIA=float(item['VALOR_SANGRIA']) if item['VALOR_SANGRIA'] is not None else 0.00,
                ID_SANGRIA_LOCAL=item['ID_SANGRIA_LOCAL'] or 0,
                ID_TERMINAL=item['ID_TERMINAL'] or 0,
                ID_ABERTURA=item['ID_ABERTURA'],
            )
            for item in self._sangrias.listar_por_abertura_desde(filtro.ID_CAIXA, data)
        ]

    def dinheiroDisponivel(self, id_caixa: int) -> float:
        """Abertura + pagamentos em DINHEIRO dos pedidos finalizados +
        reforços - sangrias (mesma conta do Delivery)."""
        abertura = self._aberturas.buscar_por_id_com_usuario(id_caixa)
        valor_abertura = float(abertura.VALOR_ABERTURA) if abertura and abertura.VALOR_ABERTURA is not None else 0.00

        pago = sum(
            float(item.TOTAL_PAGO or 0)
            for item in self._pagamentos.somar_por_forma_no_caixa(id_caixa, 'DINHEIRO')
        )

        reforco = self._reforcos.somar_por_abertura(id_caixa) or 0.00
        sangria_total = self._sangrias.somar_por_abertura(id_caixa) or 0.00

        return round(valor_abertura + pago + reforco - sangria_total, 2)

    async def gravaSangria(self, dados: sangria) -> bool:
        # +0.01 de margem pra arredondamento, mesmo critério do PDV/Delivery.
        if dados.VALOR_SANGRIA > self.dinheiroDisponivel(dados.ID_ABERTURA) + 0.01:
            raise SemDinheiroNoCaixa('Não há dinheiro em caixa suficiente para essa sangria')

        abertura = self._aberturas.buscar_por_id_com_usuario(dados.ID_ABERTURA)
        id_usuario = abertura.ID_USUARIO if abertura else 0

        self._sangrias.inserir(
            datetime.strptime(dados.DATA_SANGRIA, '%d/%m/%Y %H:%M'),
            dados.DESCRICAO_SANGRIA,
            id_usuario,
            dados.VALOR_SANGRIA,
            dados.ID_SANGRIA_LOCAL,
            dados.ID_TERMINAL,
            dados.ID_ABERTURA,
        )

        return True
