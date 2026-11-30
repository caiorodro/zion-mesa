from datetime import datetime, timedelta
from typing import List
from dateutil.relativedelta import relativedelta

from base.qBase import qBase
from infra import db
from infra.repositories.aberturaCaixaRepository import AberturaCaixaRepository
from infra.repositories.empresaRepository import EmpresaRepository
from infra.repositories.fechamentoCaixaRepository import FechamentoCaixaRepository
from infra.repositories.pedidoPagamentoRepository import PedidoPagamentoRepository
from infra.repositories.pedidoRepository import PedidoRepository
from infra.repositories.reforcoRepository import ReforcoRepository
from infra.repositories.sangriaRepository import SangriaRepository
from infra.repositories.usuarioRepository import UsuarioRepository

from models.aberturaCaixa import aberturaCaixa
from models.consistenciasCaixa import consistenciasCaixa
from models.dadosFechamento import dadosFechamento
from models.fechamentoCaixa import fechamentoCaixa
from models.filtroCAIXA import filtroCAIXA
from models.filtroFormasPagtoCaixa import filtroFormasPagtoCaixa
from models.formaPagtoCaixa import formaPagtoCaixa
from models.impressaoSangria import impressaoSangria
from models.listaDeCaixa import listaDeCaixa
from models.listaDePagamentos import listaDePagamentos
from models.listaDeUsuario import listaDeUsuario
from models.nsu import nsu
from models.pedidoCaixa import pedidoCaixa
from models.pedidosPorStatus import pedidosPorStatus
from models.resumoFechamento import resumoFechamento
from models.resumoOrigemFormaPagto import resumoOrigemFormaPagto
from models.totaisPorFormaPagto import totaisPorFormaPagto
from models.ultimosCaixas import ultimosCaixas
from models.viasImpressao import viasImpressao

from cfg.config import Config

class Caixa:

    def __init__(self):
        self.qBase = qBase()
        self.idPlanoPagtoFuturo = "1.0.2"

        self._aberturas = AberturaCaixaRepository()
        self._fechamentos = FechamentoCaixaRepository()
        self._usuarios = UsuarioRepository()
        self._pedidos = PedidoRepository()
        self._pagamentos = PedidoPagamentoRepository()
        self._sangrias = SangriaRepository()
        self._reforcos = ReforcoRepository()
        self._empresas = EmpresaRepository()

    async def gravaAberturaCaixa(self, dados: aberturaCaixa) -> int:
        with db.transaction() as conn:
            self._usuarios.zerar_caixa_delivery(conn)
            self._usuarios.marcar_caixa_delivery(dados.ID_USUARIO, conn)

            idAbertura = self._aberturas.inserir(
                datetime.strptime(dados.DATA_ABERTURA, '%d/%m/%Y %H:%M'),
                dados.VALOR_ABERTURA,
                dados.ID_USUARIO,
                conn=conn
            )

        return int(idAbertura)

    async def listCaixa(self) -> List[listaDeCaixa]:

        hoje = datetime(
            datetime.now().year,
            datetime.now().month,
            datetime.now().day,
            0,
            0,
            0)

        ontem = hoje + relativedelta(days=-1)

        query = self._aberturas.listar_abertos_desde(ontem)

        retorno = [
            listaDeCaixa(
                ID_ABERTURA = item.ID_ABERTURA,
                DATA_ABERTURA = datetime.strftime(item.DATA_ABERTURA, '%d/%m/%Y %H:%M') if item.DATA_ABERTURA is not None else '',
                VALOR_ABERTURA = float(item.VALOR_ABERTURA),
                VALOR_FECHAMENTO = float(item.VALOR_FECHAMENTO) if item.VALOR_FECHAMENTO is not None else 0.00,
                USUARIO = item.NOME_USUARIO,
                DATA_FECHAMENTO = self.buscaFechamento(item.ID_ABERTURA)
            ) for item in query
        ]

        return retorno

    def buscaFechamento(self, idAbertura):
        rec = self._fechamentos.listar_por_abertura(idAbertura)

        return datetime.strftime(rec[0].DATA_FECHAMENTO, '%d/%m/%Y %H:%M') if len(rec) > 0 else ''

    async def listUsuario(self) -> List[listaDeUsuario]:
        query = self._usuarios.listar_ativos()

        retorno = [
            listaDeUsuario(
                ID_USUARIO = item.ID_USUARIO,
                NOME_USUARIO = item.NOME_USUARIO
            ) for item in query
        ]

        return retorno

    async def getCaixa(self, filtro: filtroCAIXA) -> listaDeCaixa:
        rec = self._aberturas.buscar_por_id_com_usuario(filtro.ID_CAIXA)

        retorno = listaDeCaixa(
            ID_ABERTURA=rec.ID_ABERTURA,
            DATA_ABERTURA=datetime.strftime(rec.DATA_ABERTURA, '%d/%m/%Y %H:%M'),
            VALOR_ABERTURA=float(rec.VALOR_ABERTURA),
            VALOR_FECHAMENTO=float(rec.VALOR_FECHAMENTO) if rec.VALOR_FECHAMENTO is not None else 0,
            USUARIO = rec.NOME_USUARIO,
            DATA_FECHAMENTO = self.buscaFechamento(rec.ID_ABERTURA)
        )

        return retorno

    async def busca_Formas_de_Pagto_no_Caixa(self, filtro: filtroFormasPagtoCaixa) -> List[formaPagtoCaixa]:
        query = self._pagamentos.listar_formas_finalizadas_no_caixa(filtro.ID_CAIXA)

        x = set(
            [item.FORMA_PAGTO for item in query]
        )

        lista = sorted(
            [formaPagtoCaixa(DESCRICAO_FORMA=item) for item in x],
            key=lambda e: e.DESCRICAO_FORMA
        )

        retorno = [
            formaPagtoCaixa(
                DESCRICAO_FORMA=item.DESCRICAO_FORMA
            ) for item in lista]

        return retorno

    async def get_Totais_Por_Forma_Pagto(self, filtro: filtroFormasPagtoCaixa) -> totaisPorFormaPagto:
        totais = self._pagamentos.somar_por_forma_no_caixa(filtro.ID_CAIXA, filtro.FORMA_PAGTO)

        descontos_e_Troco = [self._pedidos.somar_troco_desconto(filtro.ID_CAIXA, filtro.FORMA_PAGTO)]

        recTroco = descontos_e_Troco[0]

        retorno = totaisPorFormaPagto(
                FORMA_PAGTO='DINHEIRO',
                TROCO=0.00,
                TOTAL_PAGTO=0.00,
                DESCONTO=0.00,
                SANGRIA=0,
                REFORCO=0,
                TOTAL_FINAL=0,
                VALOR_FECHAMENTO=0,
                DIFERENCA=0)

        try:
            retorno = [
                totaisPorFormaPagto(
                    FORMA_PAGTO=item.FORMA_PAGTO,
                    TROCO=float(recTroco.TROCO) if recTroco.TROCO is not None else 0.00,
                    TOTAL_PAGTO=float(item.TOTAL_PAGO) if item.TOTAL_PAGO is not None else 0.00,
                    DESCONTO=float(recTroco.DESCONTO) if recTroco.DESCONTO is not None else 0.00,
                    SANGRIA=0,
                    REFORCO=0,
                    TOTAL_FINAL=0,
                    VALOR_FECHAMENTO=0,
                    DIFERENCA=0
                )
                for item in totais
            ][0]
        except:
            pass

        if 'DINHEIRO' in filtro.FORMA_PAGTO.upper():
            rec = self._sangrias.somar_por_abertura(filtro.ID_CAIXA)
            retorno.SANGRIA = rec if rec is not None else 0.00

            rec = self._reforcos.somar_por_abertura(filtro.ID_CAIXA)
            retorno.REFORCO = rec if rec is not None else 0.00

        total_pagto = float(retorno.TOTAL_PAGTO) if retorno.TOTAL_PAGTO is not None else 0.00
        reforco = float(retorno.REFORCO) if retorno.REFORCO is not None else 0.00
        sangria = float(retorno.SANGRIA) if retorno.SANGRIA is not None else 0.00
        troco = float(retorno.TROCO) if retorno.TROCO is not None else 0.00

        retorno.TOTAL_FINAL = ((total_pagto + reforco) - sangria) - troco

        return retorno

    async def verificaCaixaAberto(self, filtro: filtroCAIXA) -> bool:
        abertura = self._aberturas.existe_aberto(filtro.ID_CAIXA)
        fechamento = self._fechamentos.listar_por_abertura(filtro.ID_CAIXA)

        return abertura and len(fechamento) == 0

    async def listaPagamentosPorForma(self, filtro: filtroFormasPagtoCaixa) -> List[listaDePagamentos]:
        query = self._pagamentos.listar_finalizados_por_forma_no_caixa(filtro.ID_CAIXA, filtro.FORMA_PAGTO)

        retorno = [
            listaDePagamentos(
                NUMERO_PEDIDO=item.NUMERO_PEDIDO,
                DATA_HORA=datetime.strftime(item.DATA_HORA, '%d/%m/%Y %H:%M'),
                STATUS_PEDIDO=Config.getStatus(item),
                CLIENTE=item.NOME_CLIENTE,
                TOTAL_PEDIDO=0.00 if item.TOTAL_PEDIDO is None else float(item.TOTAL_PEDIDO),
                TOTAL_PAGO=0.00 if item.VALOR_PAGO is None else float(item.VALOR_PAGO),
                CODIGO_NSU='' if item.CODIGO_NSU is None else item.CODIGO_NSU,
                ID_PAGAMENTO=item.ID_PAGAMENTO,
                VALOR_PAGO_STONE=0 if item.VALOR_PAGO_STONE is None else float(item.VALOR_PAGO_STONE)
            )
            for item in query
        ]

        return retorno

    async def gravaNSU(self, dados: nsu):
        self._pagamentos.atualizar_nsu(dados.ID_PAGAMENTO, dados.NSU)

    async def gravaFechamentoCaixa(self, dados: fechamentoCaixa) -> dadosFechamento:
        dataFechamento = datetime.strptime(dados.DATA_FECHAMENTO, '%d/%m/%Y %H:%M')

        with db.transaction() as conn:
            idFechamento = self._fechamentos.inserir(
                dados.ID_ABERTURA,
                dados.FORMA_PAGTO,
                dados.VALOR_FECHAMENTO,
                dataFechamento,
                dados.DIFERENCA,
                conn=conn
            )

            self._aberturas.atualizar_fechamento(
                dados.ID_ABERTURA,
                dados.VALOR_FECHAMENTO,
                dataFechamento,
                conn=conn
            )

        retorno = dadosFechamento(
            ID_FECHAMENTO=int(idFechamento),
            FORMA_PAGTO=dados.FORMA_PAGTO,
            DATA_FECHAMENTO=dados.DATA_FECHAMENTO,
            VALOR_FECHAMENTO=dados.VALOR_FECHAMENTO,
            DIFERENCA=dados.DIFERENCA
        )

        return retorno

    async def get_Totais_Fechamento(self, filtro: filtroFormasPagtoCaixa) -> List[dadosFechamento]:
        query = self._fechamentos.listar_por_abertura_e_forma(filtro.ID_CAIXA, filtro.FORMA_PAGTO)

        retorno = [
            dadosFechamento(
                ID_FECHAMENTO=record.ID_FECHAMENTO if record.ID_FECHAMENTO is not None else 0,
                FORMA_PAGTO=filtro.FORMA_PAGTO,
                DATA_FECHAMENTO=datetime.strftime(record.DATA_FECHAMENTO, '%d/%m/%Y %H:%M') if record.DATA_FECHAMENTO is not None else '',
                VALOR_FECHAMENTO=float(record.VALOR_FECHAMENTO) if record.VALOR_FECHAMENTO is not None else 0,
                DIFERENCA=float(record.DIFERENCA) if record.DIFERENCA is not None else 0
            )

        for record in query]

        return retorno

    async def setImpressaoCaixa(self, filtro: filtroFormasPagtoCaixa):
        self._aberturas.atualizar_impressao(
            filtro.ID_CAIXA,
            1 if filtro.NUMERO_IMPRESSORA == 0 else filtro.NUMERO_IMPRESSORA
        )

    async def getResumoFechamento(self, filtro: filtroCAIXA) -> List[resumoFechamento]:
        # Dados do resumo impresso pelo próprio terminal ao concluir o
        # fechamento (frontend views/fechamentoPrint.py) -- mesmo formato do
        # endpoint equivalente do Zion PDV.
        abertura = self._aberturas.buscar_por_id_com_usuario(filtro.ID_CAIXA)

        if abertura is None:
            return []

        fechamentos = self._fechamentos.listar_por_abertura(filtro.ID_CAIXA)

        periodoFinal = fechamentos[0].DATA_FECHAMENTO if len(fechamentos) > 0 else datetime.now()

        formasPagto = await self.busca_Formas_de_Pagto_no_Caixa(
            filtroFormasPagtoCaixa(
                ID_CAIXA=filtro.ID_CAIXA,
                FORMA_PAGTO='',
                NUMERO_IMPRESSORA=0
            )
        )

        retorno = []

        for item in formasPagto:
            totais = await self.get_Totais_Por_Forma_Pagto(
                filtroFormasPagtoCaixa(
                    ID_CAIXA=filtro.ID_CAIXA,
                    FORMA_PAGTO=item.DESCRICAO_FORMA,
                    NUMERO_IMPRESSORA=0
                )
            )

            fechamento = self._fechamentos.listar_por_abertura_e_forma(
                filtro.ID_CAIXA,
                item.DESCRICAO_FORMA
            )

            retorno.append(
                resumoFechamento(
                    USUARIO=abertura.NOME_USUARIO,
                    PERIODO_INICIAL=datetime.strftime(abertura.DATA_ABERTURA, '%d/%m/%Y %H:%M'),
                    PERIODO_FINAL=datetime.strftime(periodoFinal, '%d/%m/%Y %H:%M'),
                    FORMA_PAGTO=item.DESCRICAO_FORMA,
                    ABERTURA=float(abertura.VALOR_ABERTURA) if abertura.VALOR_ABERTURA is not None else 0,
                    TOTAL=float(totais.TOTAL_PAGTO) - float(totais.TROCO),
                    DESCONTO=float(totais.DESCONTO),
                    SANGRIA=float(totais.SANGRIA),
                    REFORCO=float(totais.REFORCO),
                    TOTAL_GERAL=float(totais.TOTAL_FINAL),
                    DIFERENCA=float(fechamento[0].DIFERENCA) if len(fechamento) > 0 and fechamento[0].DIFERENCA is not None else 0,
                    DATA_FECHAMENTO='',
                    VALOR_FECHAMENTO=float(fechamento[0].VALOR_FECHAMENTO) if len(fechamento) > 0 and fechamento[0].VALOR_FECHAMENTO is not None else 0
                )
            )

        return retorno

    async def getResumoFechamentoPorOrigem(self, filtro: filtroCAIXA) -> List[resumoOrigemFormaPagto]:
        totais = self._pagamentos.totais_agrupados_por_forma_e_origem(filtro.ID_CAIXA)

        trocoPorOrigem = {}

        retorno = []

        for item in totais:
            if item.ORIGEM not in trocoPorOrigem:
                troco = self._pedidos.somar_troco_por_origem(filtro.ID_CAIXA, item.ORIGEM)
                trocoPorOrigem[item.ORIGEM] = troco if troco is not None else 0.00

            retorno.append(
                resumoOrigemFormaPagto(
                    FORMA_PAGTO=item.FORMA_PAGTO,
                    ORIGEM=item.ORIGEM,
                    TOTAL=(float(item.TOTAL_PAGO) if item.TOTAL_PAGO is not None else 0) - trocoPorOrigem[item.ORIGEM]
                )
            )

        return retorno

    async def printSangria(self, filtro: filtroCAIXA) -> List[impressaoSangria]:
        query = self._sangrias.listar_para_impressao(filtro.ID_CAIXA)

        retorno = [
            impressaoSangria(
                DATA_SANGRIA=self.qBase.TrataDataHora(item['DATA_SANGRIA']),
                DESCRICAO_CAIXA=item['DESCRICAO_SANGRIA'] if item['DESCRICAO_SANGRIA'] is not None else '',
                VALOR_SANGRIA=round(float(item['VALOR_SANGRIA']), 2) if item['VALOR_SANGRIA'] is not None else 0,
                USUARIO_CAIXA=item['NOME_USUARIO'],
                CAIXA_DE=self.qBase.TrataDataHora(item['DATA_ABERTURA'])
            )
            for item in query
        ]

        return retorno

    async def get_Inconsistencias_Caixa(self, filtro: filtroFormasPagtoCaixa) -> List[consistenciasCaixa]:
        horaInicial = self._empresas.buscar_hora_inicial().HORA_INICIAL

        datahoraInicial = None

        try:
            datahoraInicial = datetime.today() + timedelta(
                hours=int(horaInicial[0:2]),
                minutes=int(horaInicial[3:2])
            )
        except:
            pass

        if not isinstance(datahoraInicial, datetime):
            raise Exception('Horário inicial de funcionamento da loja não foi cadastrado')

        dataHoraFinal = datetime.now() + timedelta(minutes=1)

        numeroDeCaixas = self._pedidos.listar_ids_caixa_finalizados_no_periodo(datahoraInicial, dataHoraFinal)

        retorno = []

        if numeroDeCaixas > 1:
            periodo = f'{datetime.strftime(datahoraInicial, "%d/%m/%Y %H:%M")} até {datetime.strftime(dataHoraFinal, "%d/%m/%Y %H:%M")}'

            retorno.append(
                consistenciasCaixa(
                    DATA_HORA=datetime.strftime(datetime.now(), '%d/%m/%Y %H:%M'),
                    DESCRICAO=f'Existem {numeroDeCaixas} caixa(s) aberto(s) no período de {periodo}'
                )
            )

        porStatus = self._pedidos.contar_por_status(filtro.ID_CAIXA)

        grouped = [
            pedidosPorStatus(
                STATUS=Config.getStatus(item),
                COUNT=item.NUMERO_DE_PEDIDOS
            )
            for item in porStatus
        ]

        if len(grouped) > 1:
            retorno.append(
                consistenciasCaixa(
                    DATA_HORA=datetime.strftime(datetime.now(), '%d/%m/%Y %H:%M'),
                    DESCRICAO='\n'.join([
                        f'{item.STATUS_PEDIDO}: {item.NUMERO_DE_PEDIDOS}'
                        for item in grouped
                    ])
                )
            )

        return retorno

    async def listaUltimosCaixas(self) -> List[ultimosCaixas]:
        hoje = datetime(
            datetime.now().year,
            datetime.now().month,
            datetime.now().day,
            0,
            0,
            0
        )

        ontem = hoje + relativedelta(days=-30)

        query = self._aberturas.listar_ultimos_com_usuario(ontem)

        retorno = [
            ultimosCaixas(
                ID_ABERTURA = item.ID_ABERTURA,
                DATA_ABERTURA = datetime.strftime(item.DATA_ABERTURA, '%d/%m/%Y %H:%M') if item.DATA_ABERTURA is not None else ''
            ) for item in query]

        return retorno

    async def alteraCaixaDoPedido(self, dados: pedidoCaixa):
        with db.transaction() as conn:
            self._pedidos.atualizar_caixa(dados.NUMERO_PEDIDO, dados.ID_CAIXA, conn=conn)
            self._pagamentos.atualizar_caixa_por_pedido(dados.NUMERO_PEDIDO, dados.ID_CAIXA, conn=conn)

    async def atualizaViasImpressao(self, vias: viasImpressao):
        db.execute("UPDATE tb_empresa SET VIAS_IMPRESSAO = %s", (str(vias.VIAS),))
