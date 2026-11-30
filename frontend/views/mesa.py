import asyncio
from datetime import datetime
import json
import os
import time
from typing import List

import flet as ft

from api.caixa import caixa as apiCaixa
from base.reconfig import Reconfig
from base.server import zionAPI
from base.utils import utils

from Zeus.nfceZeus import NFCeZeus
from Zeus.filaContingenciaNFCe import filaContingenciaNFCe

from models.Cliente_Endereco_Transporte import Cliente_Endereco_Transporte
from models.comboCliente import comboCliente
from models.comboEndereco import comboEndereco
from models.comboProduto import comboProduto
from models.comboTransporte import comboTransporte
from models.conclusaoPagamento import conclusaoPagamento
from models.consumoPedido import consumoPedido
from models.dadosPedido import dadosPedido
from models.dadosZe import dadosZe
from models.editPedido import editPedido, editItemPedido, editPedidoPagamento
from models.emissaoNFCe import emissaoNFCe
from models.filtroCliente import filtroCliente
from models.filtroEndereco import filtroEndereco
from models.filtroFormaPagto import filtroFormaPagto
from models.filtroIDPagamento import filtroIDPagamento
from models.filtroNumeroPedido import filtroNumeroPedido
from models.filtroProduto import filtroProduto
from models.filtroPedido import filtroPedido
from models.filtroMesa import filtroMesa
from models.filtroTransporte import filtroTransporte
from models.fiscalCliente import fiscalCliente
from models.itemPedido import itemPedido
from models.itensCozinha import itensCozinha
from models.itensSelecionados import itensSelecionados
from models.itemTributo import itemTributo
from models.listaDeEmpresa import listaDeEmpresa
from models.listaDeMesa import listaDeMesa
from models.listaFormaPagto import listaFormaPagto
from models.impressaoPedido import IMPRESSAO_PEDIDO
from models.MesaLivre import MesaLivre
from models.NFCe_Processada import NFCe_Processada
from models.novaMesa import novaMesa
from models.numeroItemPedido import numeroItemPedido
from models.pagamentoPedido import pagamentoPedido
from models.painelMesa import painelMesa
from models.pedidoCaixa import pedidoCaixa
from models.pedidoCliente import pedidoCliente
from models.prefs import prefs
from models.preConta import preConta
from models.statusDePedido import statusDePedido
from models.TOTAL_PEDIDO import TOTAL_PEDIDO
from models.ultimosCaixas import ultimosCaixas
from models.viasImpressao import viasImpressao

from superTEF.models.superTEF_Client import superTEF_Client
from superTEF.models.paymentResponse import payment_Response, pedidoPagamento_SuperTEF
from superTEF.views.payment import payment_SuperTEF

from style.zControls import (
    zLabel,
    zTextCell, 
    zTextCellHide, 
    zValueCell, 
    zButton,
    zBanner, 
    zIconButton, 
    zValueInput, 
    zButtonEditEmpresa, 
    zButtonCell,
    zAlert, 
    zTextInputPagamento, 
    zLabelCard, 
    zLabelEditPedido, 
    zAlert_YesNo_Async, 
    zButtonDeletePagamentoPedido, 
    zAlert_YesNo_Pagamento, 
    zAlert_YesNo, 
    zLabelNFCe, 
    zButtonDeleteItemPedido, 
    zLabelDelivery,
    zTextInputCliente,
    zDarkButton,
    zLabelPagamento,
    zAlert_YesNo_Cancel_Abertura,
    checkBoxCell,
    zNumberCell,
    zComboTributoCell
)

from views.caixa import caixa, fechamentoCaixa

class mesa:

    def __init__(self, pg: ft.Page):
        self.api = zionAPI()
        self.page = pg
        self.initControls()

    def on_keyboard(self, e: ft.KeyboardEvent):

        keyPressed = e.key

        if keyPressed == 'Tab':
            try:
                if self.objHistorico is None:
                    return

                tab_order = {
                    self.objHistorico.txtFiltroProduto.name: self.objHistorico.comboProdutoPedido,
                    self.objHistorico.comboProdutoPedido.name: self.objHistorico.txtQtdeItem,
                    self.objHistorico.txtQtdeItem.name: self.objHistorico.txtPrecoItem,
                    self.objHistorico.txtPrecoItem.name: self.objHistorico.btnAddItem,
                    self.objHistorico.btnAddItem.name: self.objHistorico.txtFiltroCliente,
                    self.objHistorico.txtFiltroCliente.name: self.objHistorico.txtFiltroEndereco,
                    self.objHistorico.txtFiltroEndereco.name: self.objHistorico.txtFiltroTransporte,
                    self.objHistorico.txtFiltroTransporte.name: self.objHistorico.txtAdicionalPedido,
                    self.objHistorico.txtAdicionalPedido.name: self.objHistorico.txtDescontoPedido,
                    self.objHistorico.txtDescontoPedido.name: self.objHistorico.txtDadosAdicionais,
                    self.objHistorico.txtDadosAdicionais.name: self.objHistorico.btnEnviarCozinha,
                    self.objHistorico.btnEnviarCozinha.name: self.objHistorico.btnPreConta,
                    self.objHistorico.btnPreConta.name: self.objHistorico.btnSave,
                    self.objHistorico.btnSave.name: self.objHistorico.txtFiltroProduto,
                }

                next_ctrl = tab_order.get(self.focusItem)

                if next_ctrl is not None:
                    next_ctrl.focus()
            except:
                pass

            return

        if keyPressed == 'Enter':

            if self.focusItem == self.txtFiltro.name:
                self.atualizaListaDeMesas()
                return

            try:
                if self.focusItem == self.objHistorico.txtFiltroProduto.name:
                    self.objHistorico.comboProdutoPedido.focus()

                elif self.focusItem == self.objHistorico.comboProdutoPedido.name:
                    self.objHistorico.txtQtdeItem.focus()

                elif self.focusItem == self.objHistorico.txtFiltroCliente.name:
                    self.objHistorico.txtFiltroCliente.focus()

                elif self.focusItem == self.objHistorico.txtFiltroEndereco.name:
                    self.objHistorico.txtFiltroEndereco.focus()

                elif self.focusItem == self.objHistorico.txtFiltroTransporte.name:
                    self.objHistorico.txtFiltroTransporte.focus()

                elif self.focusItem == self.objHistorico.txtDadosAdicionais.name:
                    self.objHistorico.txtDadosAdicionais.focus()

                elif self.focusItem == self.objHistorico.txtQtdeItem.name:
                    self.objHistorico.txtPrecoItem.focus()

                elif self.focusItem == self.objHistorico.txtPrecoItem.name:
                    self.objHistorico.addItemPedido()

                elif self.focusItem == self.objHistorico.txtValorPagoPedido.name:
                    self.objHistorico.addItemPagamento()

                elif self.focusItem == self.objHistorico.txtCPFNFCe.name:
                    self.objHistorico.txtCPFNFCe.focus()
            except:
                pass

            try:
                if self.focusItem == self.objCaixa.txtValorAbertura.name:
                    self.page.run_task(
                        self.objCaixa.gravaAberturaCaixa
                    ).result()
            except:
                pass

            try:
                if self.focusItem == self.objFechamento.txtValorFechamento.name:
                    self.page.run_task(
                        self.objFechamento.gravaFechamentoCaixa
                    ).result()
            except:
                pass

    def message(self, _text: str):
        print(
            f'{datetime.strftime(datetime.now(), "%d/%m/%Y %H:%M")}: {_text}'
        )

    def dismissJanela(self):
        self.janelaAberta = False
        self.focusItem = ''

    def showWarning(self, text: str, secondsToHide: int):
        self.banner = zBanner(text, self.page)
        self.page.open(self.banner)

        self.banner.btnOk.focus()

        # Avoid blocking the UI thread while auto-hiding the banner.
        self.page.run_task(self.closeWarning, secondsToHide)

    async def closeWarning(self, secondsToHide: int):
        await asyncio.sleep(max(0, secondsToHide))
        try:
            self.page.close(self.banner)
        except:
            pass

    def showAlert(self, text: str):
        self.alert = zAlert(text, self.page)
        self.page.open(
            self.alert
        )
        
        self.alert.btnOk.focus()

    def showProcessing(self):
        self._toggleProcessing(self.imgProcess)

    def showProcessingBots(self, ctrl: ft.Row):
        self._toggleProcessing(ctrl)

    def _toggleProcessing(self, ctrl: ft.Row):
        indicator = ctrl.controls[0]
        indicator.visible = not indicator.visible
        indicator.update()

    def setPrefs(self):
        nImpressora = 0

        self.prefs.IMPRESSAO_PEDIDO = self.objHistorico.impressaoNaoFiscal.value
        self.prefs.IMPRESSAO_FISCAL = self.objHistorico.impressaoFiscal.value
        self.prefs.NUMERO_IMPRESSORA = nImpressora
        self.prefs.TEF = self.objHistorico.TEF.value

        def writeFilePrefs(path: str):
            with open(path, 'w', encoding='utf-8') as fi:
                fi.write(
                    json.dumps(self.prefs.__dict__)
                )

        writeFilePrefs('cfg/prefs.json')

    def getOrigem(self) -> List[str]:
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}getOrigem',
            None
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result

            listResult = message.json()

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    def getStatusPedido(self) -> List[statusDePedido]:
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}getStatusPedido',
            None
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result

            listResult = [statusDePedido(**item) for item in message.json()]

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    async def atualizaGridStatusIFood(self):
        if len(self.tableEmpresa.rows) == 0:
            return

        rows_by_cnpj = {
            row.cells[0].content.content.value: row
            for row in self.tableEmpresa.rows
        }

        changed = False
        for empresa in self.empresasIFood:
            row = rows_by_cnpj.get(empresa.CNPJ)
            if row is None:
                continue

            new_value = f'{empresa.NOME_FANTASIA}\n{empresa.STATUS}'
            if row.cells[1].content.content.value != new_value:
                row.cells[1].content.content.value = new_value
                changed = True

        if changed:
            self.tableEmpresa.update()

    def listaMesas(self) -> List[listaDeMesa]:

        filtro = filtroMesa(
            FILTRO=self.txtFiltro.value
        )

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}listaMesas',
            filtro.__dict__
        )

        if result is None:
            self.showAlert(f'Erro interno. Verifique se o servidor {self.api.url} está funcionando')

        listResult = []

        if result.status_code == 200:
            message = result.json()

            listResult = [listaDeMesa(**item) for item in message]

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    async def finalizaPedido(self, record: pedidoCliente):

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}finalizaPedido',
            record.__dict__
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        if result.status_code == 200:
            self.atualizaListaDeMesas()
            
        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    async def confirm_finalizaPedido(self, record: pedidoCliente):
        askCancel = zAlert_YesNo_Async(
            'Confirma finalizar esse pedido?',
            self.page,
            self.finalizaPedido,
            record
        )

        self.page.open(askCancel)

    async def imprimePedido(self, record: pedidoCliente, impressao: IMPRESSAO_PEDIDO):

        data = {
            "record": record.__dict__,
            "impressao": impressao.__dict__
        }

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}imprimePedido',
            data
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            self.showWarning('Pedido enviado para a fila de impressão', 2)

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    async def enviaPedidoCozinha(self, NUMERO_PEDIDO: int):
        if not self.imgProcess.controls[0].visible:
            self.showProcessing()

        itens = [
            item.cells[0].content.content.controls[0].controls[0] 
            for item in self.tableImpressaoCozinha.rows
            if item.cells[0].content.content.controls[0].controls[0].value == True
            ]
        
        if len(itens) == 0:
            self.showProcessing()
            self.showAlert('Selecione 1 ou mais itens para enviar à cozinha')
            return
        
        desconto = 0.00

        try:
            desconto = float(self.objHistorico.txtDescontoPedido.value)
        except:
            pass

        adicional = 0.00

        totalPedido = self.objHistorico.getTotalPedido(NUMERO_PEDIDO).TOTAL_PRODUTOS

        try:
            adicional = float(self.objHistorico.txtAdicionalPedido.value)

            if self.objHistorico.cbTipoAdicional.value == f'% geral':
                adicional = round((
                    totalPedido * float(self.objHistorico.txtAdicionalPedido.value)
                    ) / 100, 2)
        except:
            pass

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}enviaPedidoCozinha',
            itensSelecionados(
                IDs=[int(item.label) for item in itens],
                PRE_CONTA=preConta(
                    NUMERO_PEDIDO=NUMERO_PEDIDO,
                    ADICIONAL=adicional,
                    DESCONTO=desconto
                ).__dict__
            ).__dict__
        )

        self.showProcessing()

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )
            return

        if result.status_code == 200:
            self.page.close(
                self.dlgImpressaoCozinha
            )

            self.showWarning(
                'itens enviados para cozinha',
                2)

            self.atualizaListaDeMesas()

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    async def confirm_cancelaPedido(self, record: pedidoCliente):
        askCancel = zAlert_YesNo_Async(
            'Confirma cancelar esse pedido?',
            self.page,
            self.cancelaPedido,
            record
        )

        self.page.open(askCancel)

    def destaqueMesa(self, rec: listaDeMesa) -> ft.colors | str:

        retorno = '#306030'

        if rec.NUMERO_PEDIDO > 0 and rec.TOTAL_PEDIDO == 0.00:
            retorno = '#63707b'

        return retorno

    def listaUltimosCaixas(self) -> List[ultimosCaixas]:

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}listaUltimosCaixas',
            None
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        retorno = []

        if result.status_code == 200:
            message = result.json()

            retorno = [ultimosCaixas(**item) for item in message]

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return retorno
    
    async def alteraCaixaDoPedido(self, dados: pedidoCaixa, cb: ft.Dropdown):
        dados.ID_CAIXA = cb.value

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}alteraCaixaDoPedido',
            dados.__dict__
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        if result.status_code == 200:
            pass

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    async def abreConsumoMesa(self, dados: consumoPedido):
        if not isinstance(self.ID_CAIXA, int):
            self.showAlert('É necessário abrir o caixa antes de abrir o consumo de uma mesa')
            return

        if self.ID_CAIXA <= 0:
            self.showAlert('É necessário abrir o caixa antes de abrir o consumo de uma mesa')
            return

        dados.ID_CAIXA = self.ID_CAIXA

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}abreConsumoMesa',
            dados.__dict__
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        if result.status_code == 200:
            message = result

            dados = message.json()

            await self.abreJanelaHistorico(
                0, 
                listaDeMesa(**dados)
                )

            self.atualizaListaDeMesas(self.objHistorico.txtFiltroProduto)

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    def cancelaAberturaMesa(self, dados: filtroMesa):
        result = self.api.makeRequest(
            'post',
            f'{self.api.url}cancelaAberturaMesa',
            dados.__dict__
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        if result.status_code == 200:
            self.atualizaListaDeMesas()

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    def confirm_cancelaAberturaMesa(self, dados: filtroMesa):
        askCancel = zAlert_YesNo_Cancel_Abertura(
            f'Confirma cancelar a abertura da mesa {dados.FILTRO}?',
            self.page,
            self.cancelaAberturaMesa,
            dados
        )

        self.page.open(askCancel)

    def preparaDadosConsumo(self, NUMERO_MESA: int) -> consumoPedido:
        dados = consumoPedido(
            NUMERO_PEDIDO=0,
            NUMERO_MESA=NUMERO_MESA,
            DATA_HORA=datetime.strftime(datetime.now(), '%d/%m/%Y %H:%M'),
            ID_CLIENTE=0,
            NOME_CLIENTE='',
            ENDERECO_CLIENTE='',
            BAIRRO_CLIENTE='',
            TELEFONE_CLIENTE='',
            ID_ENDERECO=0,
            ORIGEM='Mesa',
            STATUS_PEDIDO=3,
            ID_CAIXA=0 if self.ID_CAIXA is None else self.ID_CAIXA,
            PERCENTUAL_SERVICO=self.prefs.PERCENTUAL_SERVICO
        )

        return dados
    
    def getCard(self, record: painelMesa) -> ft.DataCell:

        item = record.MESA_PREENCHIDA

        container = None

        if isinstance(item, listaDeMesa):
            if item.NUMERO_PEDIDO == 0:
                container = self.getCard_MesaReservada(record)
            else:
                container = self.getCard_Pedido(item)

        elif record.MESA_PREENCHIDA is None:
            container = self.getCard_MesaLivre(record)

        container.width = self._cardWidth

        dCell = ft.DataCell(container)

        return dCell

    def _mesaStatusBadge(
        self,
        text: str,
        bgcolor: str,
        border_color: str,
        text_color: str = ft.colors.WHITE
    ) -> ft.Container:
        return ft.Container(
            content=ft.Text(
                text,
                color=text_color,
                size=12,
                weight=ft.FontWeight.W_600,
                text_align=ft.TextAlign.CENTER
            ),
            bgcolor=bgcolor,
            border=ft.border.all(1, border_color),
            border_radius=999,
            padding=ft.padding.symmetric(horizontal=10, vertical=4)
        )

    def _mesaCardContainer(
        self,
        content: ft.Control,
        bgcolor: str,
        border_color: str
    ) -> ft.Container:
        return ft.Container(
            bgcolor=bgcolor,
            border=ft.border.all(1, border_color),
            border_radius=18,
            padding=ft.padding.symmetric(horizontal=14, vertical=12),
            shadow=[
                ft.BoxShadow(
                    spread_radius=0,
                    blur_radius=14,
                    color=ft.colors.with_opacity(0.2, ft.colors.BLACK),
                    offset=ft.Offset(0, 4)
                )
            ],
            content=content
        )

    def getCard_MesaLivre(self, record: painelMesa) -> ft.Container:
        lbl1 = zLabelPagamento(f'{record.NUMERO_MESA}')
        lbl1.style = self._styleMesaTitulo

        lbl2 = zLabelPagamento('Mesa Livre')
        lbl2.style = self._styleMesaSubtitulo

        btnAbrirMesa = zDarkButton(f'Abrir Mesa {record.NUMERO_MESA}')
        btnAbrirMesa.style = self._styleMesaButton
        btnAbrirMesa.width = max(130, int(self._cardWidth * 0.72))
        btnAbrirMesa.height = 40
        btnAbrirMesa.bgcolor = '#1D4ED8'
        btnAbrirMesa.icon = ft.icons.TABLE_RESTAURANT
        btnAbrirMesa.icon_color = ft.colors.WHITE

        btnAbrirMesa.on_click=lambda e: self.page.run_task(
            self.abreJanelaMesaSelecionada,
            record.NUMERO_MESA
        )

        container = self._mesaCardContainer(
            bgcolor='#EEF6FF',
            border_color='#93C5FD',
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(ft.icons.TABLE_RESTAURANT, size=18, color='#1D4ED8'),
                            lbl1,
                            ft.Container(expand=True),
                            self._mesaStatusBadge('LIVRE', '#DBEAFE', '#93C5FD', '#1E3A8A')
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER
                    ),
                    ft.Row(
                        controls=[lbl2],
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Container(height=8),
                    ft.Row(
                        controls=[btnAbrirMesa],
                        alignment=ft.MainAxisAlignment.CENTER
                    )
                ],
                spacing=6,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            )
        )

        return container

    def getCard_MesaReservada(self, record: painelMesa) -> ft.Container:

        lbl1 = zLabelPagamento(f'{record.NUMERO_MESA}')
        lbl1.style = self._styleMesaTitulo

        lbl2 = zLabelPagamento('Mesa Reservada')
        lbl2.style = self._styleMesaSubtitulo

        nomeMesa = record.NOME_MESA if len(record.NOME_MESA) > 0 else 'Sem nome'
        lbl3 = zLabelPagamento(nomeMesa)
        lbl3.text_align = ft.TextAlign.CENTER
        lbl3.max_lines = 1
        lbl3.overflow = ft.TextOverflow.ELLIPSIS

        btnCancelarAbertura = zDarkButton(
            f'Cancelar'
        )

        btnCancelarAbertura.style = self._styleMesaButton

        btnCancelarAbertura.width = 120
        btnCancelarAbertura.height = 38
        btnCancelarAbertura.icon = ft.icons.CANCEL_PRESENTATION
        btnCancelarAbertura.icon_color = ft.colors.WHITE
        btnCancelarAbertura.bgcolor = '#B91C1C'
        btnCancelarAbertura.on_click = lambda e: self.confirm_cancelaAberturaMesa(
            filtroMesa(
                FILTRO=str(record.NUMERO_MESA)
            )
        )

        btnAbrirConsumo = zDarkButton(
            f'Abrir'
        )

        btnAbrirConsumo.style = self._styleMesaButton

        btnAbrirConsumo.width = 120
        btnAbrirConsumo.height = 38
        btnAbrirConsumo.icon = ft.icons.RESTAURANT_MENU
        btnAbrirConsumo.icon_color = ft.colors.WHITE
        btnAbrirConsumo.bgcolor = '#1E3A8A'

        dadosConsumo = self.preparaDadosConsumo(record.NUMERO_MESA)

        btnAbrirConsumo.on_click = lambda e: self.page.run_task(
            self.abreConsumoMesa,
            dadosConsumo
        )

        container = self._mesaCardContainer(
            bgcolor='#FFF7ED',
            border_color='#FDBA74',
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(ft.icons.PENDING_ACTIONS, size=18, color='#9A3412'),
                            lbl1,
                            ft.Container(expand=True),
                            self._mesaStatusBadge('RESERVADA', '#FFEDD5', '#FDBA74', '#9A3412')
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER
                    ),
                    ft.Row(
                        controls=[lbl2],
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Row(
                        controls=[lbl3],
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Container(height=8),
                    ft.Row(
                        controls=[btnCancelarAbertura, btnAbrirConsumo],
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=10
                    )
                ],
                spacing=6,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            )
        )

        return container

    def getCard_Pedido(self, item: listaDeMesa) -> ft.Container:
        lbl1 = zLabelCard('Zion:')
        lblZion = zLabel(f'{item.NUMERO_PEDIDO}')

        lbl2 = zLabelCard('Mesa:')

        lblMesa = zLabel(f'{item.MESA}')
        nomeMesa = f'- {item.NOME_MESA}' if len(item.NOME_MESA) > 0 else ''

        lblNomeMesa = zLabel(nomeMesa)
        dataHoraPedido = str(item.DATA_HORA).strip()
        dataHoraFormatada = dataHoraPedido

        try:
            dataPart, horaPart = dataHoraPedido.split(' ')[0], dataHoraPedido.split(' ')[1]
            if len(dataPart) >= 5 and len(horaPart) >= 5:
                dataHoraFormatada = f'{dataPart[:5]} {horaPart[:5]}'
        except:
            try:
                dt = datetime.fromisoformat(dataHoraPedido.replace('Z', '+00:00'))
                dataHoraFormatada = datetime.strftime(dt, '%d/%m %H:%M')
            except:
                pass

        lblData = zLabel(dataHoraFormatada)

        itensDoPedido = []

        try:
            itensDoPedido = [str(i).strip() for i in item.ITENS if len(str(i).strip()) > 0]
        except:
            itensDoPedido = []

        itensExibicao = itensDoPedido[:2]

        if len(itensDoPedido) > 2 and len(itensExibicao) == 2:
            itensExibicao[1] = f'{itensExibicao[1]} ...'

        itensControls = [
            ft.Text(
                value=f'- {descricao}',
                size=12,
                color=ft.colors.WHITE,
                max_lines=1,
                overflow=ft.TextOverflow.ELLIPSIS
            )
            for descricao in itensExibicao
        ]

        if len(itensControls) == 0:
            itensControls.append(
                ft.Text(
                    value='Sem itens',
                    size=12,
                    color=ft.colors.WHITE70,
                    italic=True
                )
            )

        cb_Caixa = ft.Dropdown(
            options=[
                ft.dropdown.Option(
                    key=id_abertura,
                    text=f'{data_abertura}'
                )
                for id_abertura, data_abertura in self._dadosUltimosCaixasOptions
            ],
            bgcolor=ft.colors.BLUE_50,
            color=ft.colors.BLACK87,
            width=130,
            height=40,
            text_size=12,
            border_width=1,
            focused_border_color = ft.colors.BLUE_600,
            focused_color = ft.colors.BLACK,
            on_change=lambda e: self.page.run_task(
                self.alteraCaixaDoPedido,
                pedidoCaixa(
                    NUMERO_PEDIDO=item.NUMERO_PEDIDO,
                    ID_CAIXA=0
                ),
                cb_Caixa
            )
            )

        cb_Caixa.value = item.ID_CAIXA

        lbl11 = zLabelCard('Total:')
        lblTotalPedido = zLabel(f'{utils.currencyFormat(item.TOTAL_PEDIDO)}')

        lbl12 = zLabelCard('Pago:')
        lblTotalPago = zLabel(f'{utils.currencyFormat(item.TOTAL_PAGO)}')

        lbl13 = ft.Text('', size=12, weight=ft.FontWeight.W_600, color=ft.colors.WHITE)

        if item.TOTAL_PAGO > 0.00 and item.TOTAL_PAGO < item.TOTAL_PEDIDO:
            lbl13.value = 'PARCIAL'

        if item.TOTAL_PAGO == 0.00 and item.TOTAL_PEDIDO > 0.00:
            lbl13.value = 'CONSUMO'

        if item.TOTAL_PAGO > 0.00 and item.TOTAL_PAGO >= item.TOTAL_PEDIDO:
            lbl13.value = 'PAGO'

        ibSelect = ft.IconButton(
            bgcolor='#2563EB',
            icon=ft.icons.ADD,
            icon_color=ft.colors.WHITE,
            tooltip='Editar / Consultar pedido',
            hover_color=ft.colors.BLUE_700,
            focus_color=ft.colors.BLUE_700,
            on_click = lambda e: self.page.run_task(
                self.abreJanelaHistorico,
                0,
                item
            )
        )

        ibFiscal = ft.IconButton(
            bgcolor='#16A34A',
            icon=ft.icons.QR_CODE,
            icon_color=ft.colors.WHITE,
            tooltip='Cupom fiscal / SAT / NF-e',
            hover_color=ft.colors.GREEN_700,
            focus_color=ft.colors.GREEN_700,
            on_click = lambda e: self.page.run_task(
                self.abreJanelaHistorico,
                2,
                item
            )
        )

        ibPagamentos = ft.IconButton(
            bgcolor='#F59E0B',
            icon=ft.icons.CREDIT_CARD,
            icon_color=ft.colors.WHITE,
            tooltip='Pagamentos do pedido',
            hover_color=ft.colors.AMBER_700,
            focus_color=ft.colors.AMBER_700,
            on_click = lambda e: self.page.run_task(
                self.abreJanelaHistorico,
                1,
                item
            )
        )

        ibPreconta = ft.IconButton(
            bgcolor='#EA580C',
            icon=ft.icons.RECEIPT,
            icon_color=ft.colors.WHITE,
            tooltip='Imprimir pré-conta',
            hover_color=ft.colors.ORANGE_700,
            focus_color=ft.colors.ORANGE_700,
            on_click = lambda e: self.page.run_task(
                self.imprimePreConta,
                item.NUMERO_PEDIDO,
                item.VALOR_ADICIONAL,
                item.DESCONTO
            )
        )

        rowHeight = 18

        rowBtn = ft.Row([
            ft.Column(
                controls=[ibSelect]
            ),
            ft.Column(
                controls=[ibPagamentos]
            ),
            ft.Column(
                controls=[ibPreconta]
            ),
            ft.Column(
                controls=[ibFiscal]
            )],
            height=40,
            alignment=ft.MainAxisAlignment.CENTER
        )

        if (item.TOTAL_PEDIDO == 0.00 and item.TOTAL_PAGO == 0.00) or \
            (item.TOTAL_PEDIDO > 0.00 and item.TOTAL_PAGO == 0.00) or \
            (item.TOTAL_PEDIDO > 0.00 and item.TOTAL_PAGO < item.TOTAL_PEDIDO) or \
            (item.TOTAL_PEDIDO > 0.00 and item.TOTAL_PAGO >= item.TOTAL_PEDIDO):

            rowBtn.controls.append(
                ft.Column(
                    controls=[
                        self._mesaStatusBadge(
                            lbl13.value,
                            '#334155',
                            '#475569',
                            ft.colors.WHITE
                        )
                    ]
                )
            )

        if item.TOTAL_PEDIDO == 0.00 and item.TOTAL_PAGO == 0.00:
            try:
                for i in rowBtn.controls[1:]:
                    i.visible = False
            except:
                pass

        elif item.TOTAL_PEDIDO > 0.00 and item.TOTAL_PAGO < item.TOTAL_PEDIDO:
            rowBtn.controls.remove(rowBtn.controls[3])

        colorStatusMesa = self.destaqueMesa(item)

        container = self._mesaCardContainer(
            bgcolor=colorStatusMesa,
            border_color='#334155',
            content=ft.Column(
                controls=[
                    ft.Row([
                        ft.Column(
                            controls=[cb_Caixa]
                        ),
                        ft.Column(
                            controls=[lbl1]
                        ),
                        ft.Column(
                            controls=[lblZion]
                        )],
                        height=rowHeight + 22,
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Row([
                        ft.Column(
                            controls=[lblData]
                        ),
                        ft.Column(
                            controls=[lbl2]
                        ),
                        ft.Column(
                            controls=[lblMesa]
                        ),
                        ft.Column(
                            controls=[lblNomeMesa]
                        )],
                        height=rowHeight + 10,
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Row([
                        ft.Column(
                            controls=[lbl11]
                        ),
                        ft.Column(
                            controls=[lblTotalPedido]
                        ),
                        ft.Column(
                            controls=[lbl12]
                        ),
                        ft.Column(
                            controls=[lblTotalPago]
                        )],
                        height=rowHeight + 6,
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Container(
                        bgcolor=ft.colors.with_opacity(0.12, ft.colors.BLACK),
                        border_radius=8,
                        padding=ft.padding.symmetric(horizontal=8, vertical=5),
                        content=ft.Column(
                            controls=itensControls,
                            spacing=1,
                            tight=True
                        )
                    ),
                    ft.Divider(height=8, color=ft.colors.with_opacity(0.15, ft.colors.WHITE)),
                    rowBtn
                ],
                spacing=3
            )
        )

        return container
    
    def preencheMesasLivresOcupadas(self, listaFinal: List[painelMesa]):
        cells = []
        rows = []

        for idx, item in enumerate(listaFinal):
            cells.append(self.getCard(item))

            if (idx +1) % 4 == 0:
                rows.append(
                    ft.DataRow(cells)
                )

                cells = []

        if cells:
            rows.append(
                ft.DataRow(cells)
            )

        self.tableMesas1.rows = rows
        self.tableMesas1.update()

    def atualizaListaDeMesas(self, inputFocus=None):
        self.showProcessing()

        try:
            self.dadosUltimosCaixas = self.listaUltimosCaixas()
            self._dadosUltimosCaixasOptions = [
                (item.ID_ABERTURA, item.DATA_ABERTURA)
                for item in self.dadosUltimosCaixas
            ]

            lista = self.listaMesas()
            ordered = sorted(lista, key=lambda e: e.MESA)

            listaFinal = self.preencheNovaListaMesa(
                ordered,
                self._mesaLayout
            )

            self.preencheMesasLivresOcupadas(listaFinal)

            if inputFocus is None:
                self.txtFiltro.focus()
            else:
                inputFocus.focus()
        finally:
            self.showProcessing()

    def preencheNovaListaMesa(self, ordered: List[listaDeMesa], lista1: tuple) -> List[painelMesa]:

        colPreenchida1 = []
        mesasOcupadas = {item.MESA: item for item in ordered}

        for fileira in lista1:
            for numero in fileira:
                mesa = mesasOcupadas.get(numero)
                if mesa is None:
                    continue

                colPreenchida1.append(
                    painelMesa(
                        NUMERO_MESA=mesa.MESA,
                        NOME_MESA=mesa.NOME_MESA,
                        MESA_PREENCHIDA=mesa,
                        MESA_LIVRE=None,
                        ORDEM=0
                    )
                )

        mesasPreenchidas = {item.NUMERO_MESA for item in colPreenchida1}

        for fileira in lista1:
            colPreenchida1.extend([
                painelMesa(
                    NUMERO_MESA=numero,
                    NOME_MESA='',
                    MESA_PREENCHIDA=None,
                    MESA_LIVRE=numero,
                    ORDEM=1
                )
                for numero in fileira if numero not in mesasPreenchidas
            ])

        if self.comboStatusMesa.value in ['Todas']:
            colPreenchida1 = sorted(colPreenchida1, key=lambda e: e.NUMERO_MESA)

        elif self.comboStatusMesa.value in ['Consumo']:
            colPreenchida1 = sorted(colPreenchida1, key=lambda e: e.ORDEM)

        elif self.comboStatusMesa.value in ['Livre']:
            colPreenchida1 = sorted(colPreenchida1, key=lambda e: e.ORDEM, reverse=True)

        self.lblCountMesasConsumo.value = f'Mesas em consumo: {len(ordered)}'
       
        countMesaLivre = (len(lista1) * len(self.tableMesas1.columns)) - len(ordered)

        self.lblCountMesasLivres.value = f'Mesas livres: {countMesaLivre}'
        self.lblCountMesasConsumo.update()
        self.lblCountMesasLivres.update()

        return colPreenchida1

    async def reconfigAPI(self):
        re = Reconfig()
        await re.reconfigIP()
        self.api = zionAPI()

    def startReading(self):

        if not self.api.makeConnectionTest():
            self.page.run_task(self.reconfigAPI)

        self.objCaixa = caixa(self)

        self.atualizaListaDeMesas()

        self.txtFiltro.focus()

    def setDataPeriodo(self, btn: zButton, dt: ft.DatePicker):
        try:
            self.page.close(dt)
        except:
            pass

        value = ' '.join([
            datetime.strftime(dt.value, "%d/%m/%Y")
            ])

        btn.text = value
        btn.update()

    def abreJanelaPeriodo(self):

        content1 = ft.Column(
            controls=[
                ft.Row([
                    ft.Column(
                        controls=[zLabel('')],
                        width=10
                    ),
                    ft.Column(
                        controls=[
                            zLabel(''),
                            self.btnSelecionarDataInicial
                        ]
                    )
                ]),
                ft.Row([
                    ft.Column(
                        controls=[zLabel('')],
                        width=10
                    ),
                    ft.Column(
                        controls=[self.btnSelecionarDataFinal]
                    )
                ]),
                ft.Row([
                    ft.Column(
                        controls=[zLabel('')],
                        width=45
                    ),
                    ft.Column(
                        controls=[zLabel(''), self.btnClear]
                    ),
                    ft.Column(
                        controls=[zLabel('')],
                        width=30
                    ),
                    ft.Column(
                        controls=[zLabel(''), self.btnApply]
                    )
                ])
            ]
        )

        self.dlgPeriodo = ft.AlertDialog(
            bgcolor=ft.colors.WHITE,
            title=ft.Text(
                'Período de pedidos',
                font_family = "Roboto",
                color = '#2E3349',
                style = ft.TextStyle(
                    size=20, 
                    weight=ft.FontWeight.BOLD
                    )
            ),
            content=ft.Container(
                width=70,
                height=210,
                content=content1
            ),

            on_dismiss=lambda e: self.dismissJanela()
        )

        self.page.open(self.dlgPeriodo)

        self.janelaAberta = True

    def conclui_Configuracao_IFood(self):
        self.setPrefs()
        self.page.close(self.dlgConfigIFood)

    def editaEmpresa(self, record: listaDeEmpresa):
        self.idEmpresaIFood = record.ID_EMPRESA
        self.txtMerchantID.value = record.MERCHANT_ID_IFOOD
        self.txtMerchantID.focus()

    async def atualizaMerchantID(self):
        if self.idEmpresaIFood == 0:
            return
        
        dados = listaDeEmpresa(
            ID_EMPRESA=self.idEmpresaIFood,
            NOME_FANTASIA='',
            CNPJ='',
            MERCHANT_ID_IFOOD=self.txtMerchantID.value
        ).__dict__

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}atualizaMerchantID',
            dados
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        if result.status_code == 200:
            pass

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    async def listaEmpresa(self) -> List[listaDeEmpresa]:

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}listaEmpresa',
            None
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result.json()

            listResult = [listaDeEmpresa(**item) for item in message]

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    def atualizaListaEmpresa(self):
        dados = self.page.run_task(
            self.listaEmpresa
        ).result()

        self.tableEmpresa.rows = [
            ft.DataRow(
                cells=[
                    zTextCell(item.CNPJ),
                    zTextCell(item.NOME_FANTASIA[0:25] if len(item.NOME_FANTASIA) > 25 else item.NOME_FANTASIA),
                    zButtonEditEmpresa(
                        self.editaEmpresa, 
                        item
                    )
                ]
            )
            for item in dados
        ]

        self.tableEmpresa.update()

        self.page.run_task(
            self.atualizaGridStatusIFood
        ).result()

    async def atualizaSaidas(self, bot: str):

        processingCtrl = self.imgProcessBotAceite if 'botZe' in bot else self.imgProcessBotLeitura
        self.showProcessingBots(processingCtrl)

        try:
            dirSaidas = os.path.join(
                os.getcwd(),
                'saida'
            )

            if not os.path.isdir(dirSaidas):
                return
            
            def getContentFile(_file: str) -> str:
                content = ''
                with open(_file, 'r', encoding='utf-8') as fi:
                    content = fi.read()

                return content

            entries = [
                entry
                for entry in os.scandir(dirSaidas)
                if entry.is_file()
            ]
            entries.sort(key=lambda entry: entry.stat().st_ctime, reverse=True)

            saidas = [
                getContentFile(entry.path)
                for entry in entries
                if entry.name.endswith('.txt') and bot in entry.name
            ]

            for entry in entries:
                try:
                    os.remove(entry.path)
                except:
                    pass

            if len(saidas) > 0:
                if  bot == 'botZe':
                    self.txtBotAceite.value = '\n'.join(saidas)
                    self.txtBotAceite.update()
                elif bot == 'botLe':
                    self.txtBotLeitura.value = '\n'.join(saidas)
                    self.txtBotLeitura.update()
        except:
            pass
        finally:
            self.showProcessingBots(processingCtrl)

    async def verifica_Bots_Ze(self):
        self.btnStartAceite.disabled = True
        self.btnReStartAceite.disabled = True
        self.btnStopAceite.disabled = True
        self.btnStartLeitura.disabled = True
        self.btnReStartLeitura.disabled = True
        self.btnStopLeitura.disabled = True

        if not await utils.isRunning(self.fileBotAceite):
            self.txtBotAceite.value = 'Bot de integração de pedidos está fechado. Clique no botão verde abaixo para iniciar'
            self.btnStartAceite.disabled = False

        else:
            self.btnStopAceite.disabled = False
            self.btnReStartAceite.disabled = False

        await self.atualizaSaidas('botZe')

        if not await utils.isRunning(self.fileBotLeitura):
            self.txtBotLeitura.value = 'Bot de Leitura de pedidos está fechado. Clique no botão verde abaixo para iniciar'
            self.btnStartLeitura.disabled = False

        else:
            self.btnStopLeitura.disabled = False
            self.btnReStartLeitura.disabled = False

        await self.atualizaSaidas('botLe')

        for item in (
            self.btnStartAceite,
            self.btnReStartAceite,
            self.btnStopAceite,
            self.btnStartLeitura,
            self.btnReStartLeitura,
            self.btnStopLeitura,
            self.txtBotAceite,
            self.txtBotLeitura,
            self.txtBotAceite
        ):
            item.update()
    
    async def getLoginZe(self):
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}getLoginZe',
            None
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result.json()

            listResult = dadosZe(**message)

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult
    
    async def atualizaDadosZe(self):
        dados = dadosZe(
            EMAIL=self.txtLoginZe.value,
            SENHA=self.txtSenhaZe.value
        )

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}atualizaDadosZe',
            dados.__dict__
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        if result.status_code == 200:
            pass

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    def abreJanelaConfigIFood(self):

        style1 = ft.ButtonStyle(
            text_style=ft.TextStyle(
                size=16
            ),
            bgcolor='#000080',
            color=ft.colors.WHITE
        )

        btnSaveConfig = zButton('Concluir configurações')
        btnSaveConfig.icon=ft.icons.SAVE
        btnSaveConfig.width=400
        btnSaveConfig.height=35
        btnSaveConfig.style = style1
        btnSaveConfig.icon_color = ft.colors.WHITE

        btnSaveConfig.on_click=lambda e: self.conclui_Configuracao_IFood()

        content1 = ft.Column(
            controls=[
                ft.Row([
                    ft.Column(
                        controls=[
                            self.lblTableEmpresaIFood, 
                            self.tableEmpresa
                            ]
                    ),
                    ft.Column(
                        controls=[
                            self.lblMerchantID,
                            self.txtMerchantID,
                            self.lblViasIFood,
                            self.txtNumeroViasImpressaoIFood,
                            self.cb_imprimirPedidoIntegradoIFood,
                            self.cb_aceiteAutomaticoIFood,
                            self.cb_despachoAutomatico,
                            zLabel(''),
                            btnSaveConfig
                        ]
                    )
                ],
                height=380,
                scroll=ft.ScrollMode.AUTO)
            ]
        )

        self.dlgConfigIFood = ft.AlertDialog(
            bgcolor=ft.colors.WHITE,
            title=ft.Text(
                'Configurações de integração IFood',
                font_family = "Roboto",
                color = '#2E3349',
                style = ft.TextStyle(
                    size=20, 
                    weight=ft.FontWeight.BOLD
                    )
            ),
            content=ft.Container(
                content=content1,
                height=380,
                width=1000
            ),

            on_dismiss=lambda e: self.dismissJanela()
        )

        self.page.open(self.dlgConfigIFood)

        self.idEmpresaIFood = 0
        self.txtMerchantID.value = ''
        self.txtMerchantID.update()

        self.atualizaListaEmpresa()

        self.janelaAberta = True

    def abreJanelaConfigZe(self):
        widthBtn = 40

        buttonsAceite = ft.Row([
            ft.Column(
                controls=[self.btnStartAceite],
                width=widthBtn
            ),
            ft.Column(
                controls=[self.btnReStartAceite],
                width=widthBtn
            ),
            ft.Column(
                controls=[self.btnStopAceite],
                width=widthBtn
            ),
            ft.Column(
                controls=[self.imgProcessBotAceite],
                width=widthBtn
            ),
            ft.Column(
                controls=[zLabel('')],
                width=250
            ),
            ft.Column(
                controls=[self.btnRefreshAceite]
            )
        ])

        buttonsLeitura = ft.Row([
            ft.Column(
                controls=[self.btnStartLeitura],
                width=widthBtn
            ),
            ft.Column(
                controls=[self.btnReStartLeitura],
                width=widthBtn
            ),
            ft.Column(
                controls=[self.btnStopLeitura],
                width=widthBtn
            ),
            ft.Column(
                controls=[self.imgProcessBotLeitura],
                width=widthBtn
            ),
            ft.Column(
                controls=[zLabel('')],
                width=250
            ),
            ft.Column(
                controls=[self.btnRefreshAceite]
            )
        ])

        content1 = ft.Column(
            controls=[
                ft.Row([
                    ft.Column(
                        controls=[
                            self.lblLoginZe, 
                            self.txtLoginZe,
                            self.lblSenhaZe,
                            self.txtSenhaZe,
                            self.cb_aceiteAutomaticoZe,
                            self.lblViasZe,
                            self.txtNumeroViasImpressaoZe
                        ]),
                        ft.Column(
                            controls=[
                                self.lblBotAceite,
                                self.txtBotAceite,
                                buttonsAceite,
                                self.lblBotLeitura,
                                self.txtBotLeitura,
                                buttonsLeitura
                            ]
                        )
                    ])
                ],
                height=400,
                scroll=ft.ScrollMode.AUTO
            )
        
        self.dlgConfigZe = ft.AlertDialog(
            bgcolor=ft.colors.WHITE,
            title=ft.Text(
                'Configurações de integração Zé delivery',
                font_family = "Roboto",
                color = '#2E3349',
                style = ft.TextStyle(
                    size=20, 
                    weight=ft.FontWeight.BOLD
                    )
            ),
            content=ft.Container(
                content=content1,
                height=400,
                width=1000
            ),

            on_dismiss=lambda e: self.dismissJanela()
        )

        self.page.open(self.dlgConfigZe)

        dZe = self.page.run_task(
            self.getLoginZe
        ).result()

        self.txtLoginZe.value = dZe.EMAIL
        self.txtSenhaZe.value = dZe.SENHA

        self.txtLoginZe.update()
        self.txtSenhaZe.update()

        self.page.run_task(
            self.verifica_Bots_Ze
        ).result()

        self.janelaAberta = True

    def abreJanelaCaixa(self):
        if self.objCaixa is None:
            self.objCaixa = caixa(self)

        self.objCaixa.abreJanelaCaixa()

    async def abreJanelaFechamentoCaixa(self):

        if self.objFechamento is None:
            self.objFechamento = fechamentoCaixa(self)

        if not isinstance(self.ID_CAIXA, int):
            self.showAlert('É necessário abrir o caixa para consultar / registrar Fechamento(s) de caixa')
            return

        if self.ID_CAIXA <= 0:
            self.showAlert('É necessário abrir o caixa para consultar / registrar Fechamento(s) de caixa')
            return

        caixaOk = False

        try:
            self.objFechamento.itemCaixa = await apiCaixa().getCaixa(self.ID_CAIXA)
            caixaOk = True
        except:
            self.showAlert('Erro ao obter os dados do caixa aberto. Tente reiniciar o sistema')

        if not caixaOk:
            return

        self.page.open(
            self.objFechamento.dlgFechamento
        )

        cx1 = self.objFechamento.itemCaixa

        x = '\n'.join((
            'Dados de abertura:',
            f'{cx1.DATA_ABERTURA}',
            f'{cx1.USUARIO}', 
            ''
        ))

        self.objFechamento.lblCaixaAtual.value = x
        self.objFechamento.lblCaixaAtual.update()

        self.janelaAberta = True
        self.objFechamento.txtValorFechamento.focus()

        await self.objFechamento.busca_Formas_de_Pagto_no_Caixa()
        await self.objFechamento.getTotalVenda()

    async def setViasImpressao(self, ctrl: zTextInputPagamento):
        self.setPrefs()

        vias = 1

        try:
            vias = int(ctrl.value)
        except:
            pass

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}atualizaViasImpressao',
            viasImpressao(
                VIAS=vias
            ).__dict__
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        if result.status_code == 200:
            pass

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    async def getCupomFiscal(self, filtro: filtroPedido):
        self.objHistorico.showProcessingNFCe()

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}getCupomFiscal',
            filtro.__dict__
        )

        if result is None:
            self.objHistorico.showProcessingNFCe()

            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

            return

        if result.status_code == 200:
            htmlDoc = result.text

            os.system(htmlDoc)

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        self.objHistorico.showProcessingNFCe()

    async def abreJanelaNovaMesa(self):

        if not isinstance(self.ID_CAIXA, int):
            self.showAlert('É necessário abrir o caixa para consultar / registrar Fechamento(s) de caixa')
            return

        if self.ID_CAIXA <= 0:
            self.showAlert('É necessário abrir o caixa para consultar / registrar Fechamento(s) de caixa')
            return

        self.page.open(
            self.dlgNovaMesa
        )

        mesas = await self.getMesasLivres()

        self.tableNovaMesa.rows = [
            ft.DataRow(cells=[
                zButtonCell(
                    self.abreNovaMesa, 
                        novaMesa(
                            MESA=int(record.MESA),
                            NOME_MESA='',
                            NUMERO_PEDIDO=0
                        )
                )
            ])
            for record in mesas
        ]

        self.tableNovaMesa.update()

    async def abreJanelaImpressaoCozinha(self, filtro: filtroNumeroPedido):

        if not isinstance(self.ID_CAIXA, int):
            self.showAlert('É necessário abrir o caixa para consultar / registrar Fechamento(s) de caixa')
            return

        if self.ID_CAIXA <= 0:
            self.showAlert('É necessário abrir o caixa para consultar / registrar Fechamento(s) de caixa')
            return

        self.page.open(
            self.dlgImpressaoCozinha
        )

        itens = await self.getItensImpressaoCozinha(
            filtroNumeroPedido(
                NUMERO_PEDIDO=filtro.NUMERO_PEDIDO
            )
        )

        self.tableImpressaoCozinha.rows = [
            ft.DataRow(cells=[
                checkBoxCell(record.ID_ATENDIMENTO),
                zTextCell(record.DESCRICAO_PRODUTO, 500)
            ])
            for record in itens
        ]

        self.tableImpressaoCozinha.update()

    async def abreJanelaMesaSelecionada(self, nMesa: int):
        if not isinstance(self.ID_CAIXA, int):
            self.showAlert('É necessário abrir o caixa para consultar / registrar Fechamento(s) de caixa')
            return

        if self.ID_CAIXA <= 0:
            self.showAlert('É necessário abrir o caixa para consultar / registrar Fechamento(s) de caixa')
            return

        self.page.open(
            self.dlgMesaSelecionada
        )

        self.mesaSelecionada = nMesa

        self.btnMesaSelecionada.text = f'Abrir Mesa {nMesa}'
        self.btnMesaSelecionada.update()

        self.nomeMesaSelecionada.value = ''
        self.nomeMesaSelecionada.focus()

    async def getMesasLivres(self) -> List[MesaLivre]:
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}getMesasLivres',
            None
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

            return

        if result.status_code == 200:
            message = result.json()

            return [MesaLivre(**item) for item in message]

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    def abreMesaSelecionada(self):
        if not isinstance(self.ID_CAIXA, int):
            self.showAlert('É necessário abrir o caixa para consultar / registrar Fechamento(s) de caixa')
            return

        if self.ID_CAIXA <= 0:
            self.showAlert('É necessário abrir o caixa para consultar / registrar Fechamento(s) de caixa')
            return
        
        record = novaMesa(
            MESA=self.mesaSelecionada,
            NOME_MESA=self.nomeMesaSelecionada.value,
            NUMERO_PEDIDO=0
        )

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}abreNovaMesa',
            record.__dict__
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

            return

        if result.status_code == 200:
            self.page.close(self.dlgMesaSelecionada)
            self.atualizaListaDeMesas()

            dadosConsumo = self.preparaDadosConsumo(self.mesaSelecionada)

            self.page.run_task(
                self.abreConsumoMesa, dadosConsumo
            ).result()

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    def abreNovaMesa(self, record: novaMesa, nomeMesaAtual: str):
        if not isinstance(self.ID_CAIXA, int):
            self.showAlert('É necessário abrir o caixa para consultar / registrar Fechamento(s) de caixa')
            return

        if self.ID_CAIXA <= 0:
            self.showAlert('É necessário abrir o caixa para consultar / registrar Fechamento(s) de caixa')
            return
        
        record.NOME_MESA = nomeMesaAtual

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}abreNovaMesa',
            record.__dict__
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

            return

        if result.status_code == 200:
            self.page.close(self.dlgNovaMesa)
            self.atualizaListaDeMesas()

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    async def getItensImpressaoCozinha(self, filtro: filtroNumeroPedido) -> List[itensCozinha]:
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}getItensImpressaoCozinha',
            filtro.__dict__
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

            return

        if result.status_code == 200:
            message = result.json()

            return [itensCozinha(**item) for item in message]

        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    async def imprimePreConta(self, NUMERO_PEDIDO: int, ADICIONAL: float, DESCONTO: float):

        if not self.imgProcess.controls[0].visible:
            self.showProcessing()

        dados = preConta(
            NUMERO_PEDIDO=NUMERO_PEDIDO,
            ADICIONAL=ADICIONAL,
            DESCONTO=DESCONTO
        )

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}imprimePreConta',
            dados.__dict__
        )

        if result is None:
            self.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

            return

        if result.status_code == 200:
            self.showWarning('Pré-conta enviada com sucesso', 2)
 
        elif result.status_code not in [200]:
            self.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )
            
        self.showProcessing()

    def marcaItensCozinha(self):

        def checkIt(row):
            item = row.cells[0].content.content.controls[0].controls[0]
            item.value = not item.value
            item.update()

        for item in self.tableImpressaoCozinha.rows:
            checkIt(item)

    def resizeTables(self):
        h = int(self.page.height * .86)

        row = self.content1.controls[2]

        row.height = h

        row.controls[0].height = h

        self.content1.update()

        self._width = self.page.width
        self._cardWidth = int(self._width / 5) + 15

        def setWidth(table: ft.DataTable):
            table.width = self._width

        setWidth(self.tableMesas1)

        for col in row.controls:
            col.width = self.page.width - 148

        row.update()
        self.tableMesas1.update()

    async def abreJanelaHistorico(self, nTab: int, record: listaDeMesa):
        if self.objHistorico is None:
            self.objHistorico = historicoPedido(self)

        self.objHistorico.pedidoSelecionado = record

        self.page.open(self.objHistorico.dlgPedidos)
        self.objHistorico.tabs.selected_index = nTab
        self.objHistorico.tabs.update()

        if nTab == 0:
            await self.objHistorico.getPedido(record)

            # Garante o foco no filtro de produtos ao abrir a mesa, mesmo que
            # a atualização da grade de mesas (atualizaListaDeMesas) dispute
            # o foco logo em seguida.
            await asyncio.sleep(0.05)
            self.objHistorico.txtFiltroProduto.focus()

        elif nTab == 1:
            self.objHistorico.listaPagamentos()

        elif nTab == 2:
            self.objHistorico.preparaEmissaoNFce()

    def initControls(self):
        self.ID_CAIXA = None
        self.dadosUltimosCaixas = []
        self._dadosUltimosCaixasOptions = []
        self._styleMesaTitulo = ft.TextStyle(size=22, weight=ft.FontWeight.BOLD)
        self._styleMesaSubtitulo = ft.TextStyle(size=15, weight=ft.FontWeight.W_500)
        self._styleMesaButton = ft.ButtonStyle(text_style=ft.TextStyle(size=13, weight=ft.FontWeight.W_600))

        self.page.on_keyboard_event = self.on_keyboard

        filaContingenciaNFCe.iniciarThreadDeEnvio()

        # Fila de notas JÁ autorizadas pela SEFAZ cujo POST pro backend
        # (finalizaNFCe_V2) falhou na hora -- reenvia sozinha quando o
        # backend voltar (ver Zeus/filaAtualizacaoNFCe.py).
        from Zeus.filaAtualizacaoNFCe import filaAtualizacaoNFCe
        filaAtualizacaoNFCe.iniciarThreadDeEnvio()

        content = ''
        filePrefs = 'cfg/prefs.json'

        def writeFilePrefs(file):
            with open(file, 'w', encoding='utf-8') as fi:
                fi.write(
                    json.dumps(
                        prefs(
                            IMPRESSAO_PEDIDO=False,
                            IMPRESSAO_FISCAL=False,
                            NUMERO_IMPRESSORA=0,
                            PERCENTUAL_SERVICO=0
                        ).__dict__
                    )
                )

        if not os.path.exists(filePrefs):
            writeFilePrefs(filePrefs)

        with open(filePrefs, 'r', encoding='utf-8') as fi:
            content = fi.read()

        self.prefs = prefs(**json.loads(content))

        self.empresasIFood = []
        self.statusEmpresa = []
        self.tokenIFood = []

        self.imgProcess = ft.Row(
            [ft.CupertinoActivityIndicator(
                radius=20,
                color=ft.colors.WHITE70,
                animating=True,
                visible=False
            )],
            alignment=ft.MainAxisAlignment.CENTER
        )

        self.logo = ft.Row(
            [
                ft.Image(
                    src="img/zion1.png",
                    width=71,
                    height=29
                )
            ],
            alignment=ft.MainAxisAlignment.CENTER
        )

        def onFocusItem(e):           
            try:
                self.focusItem = e.control.name
            except:
                pass

        lblFiltro = zLabelDelivery('Filtro (nome da mesa / Nr. pedido)')
        self.txtFiltro = zTextInputPagamento('')
        self.txtFiltro.width = 260
        self.txtFiltro.on_focus = onFocusItem
        self.txtFiltro.name = 'txtFiltroHistorico'

        lblStatusMesa = zLabelDelivery('Situação de mesa')

        self.comboStatusMesa = ft.Dropdown(
            options=[
                ft.dropdown.Option(key=f'Todas',text=f'Todas'),
                ft.dropdown.Option(key=f'Consumo',text=f'Mesas em consumo'),
                ft.dropdown.Option(key=f'Livre',text=f'Mesas livres')
            ],
            bgcolor='#2E3349',
            color=ft.colors.WHITE,
            width=170,
            border_width = 1,
            on_focus=onFocusItem,
            value='Todas',
            focused_border_color = ft.colors.BLUE_600,
            focused_color = ft.colors.WHITE,
            on_change=lambda e: self.atualizaListaDeMesas()
        )

        btnRefresh = zIconButton()
        btnRefresh.icon = ft.icons.REFRESH

        btnRefresh.on_click = lambda e: self.atualizaListaDeMesas()
        btnRefresh.name='btnRefresh'
        btnRefresh.on_focus = onFocusItem

        self.lblCountMesasConsumo = zLabelDelivery('Mesas em consumo: ')
        self.lblCountMesasConsumo.color=ft.colors.YELLOW_400
        self.lblCountMesasConsumo.style = ft.TextStyle(weight=ft.FontWeight.BOLD)

        self.lblCountMesasLivres = zLabelDelivery('Mesas livres: ')
        self.lblCountMesasLivres.color=ft.colors.GREEN_ACCENT
        self.lblCountMesasLivres.style = ft.TextStyle(weight=ft.FontWeight.BOLD)

        rec = 'ABRIR O CAIXA'
        self.btnCaixa = zButton(rec)
        self.btnCaixa.bgcolor = ft.colors.RED_400
        self.btnCaixa.height=50
        self.btnCaixa.on_click = lambda e: self.abreJanelaCaixa()

        self.btnFechamento = zButton('Fechamento')
        self.btnFechamento.bgcolor = ft.colors.BLUE_800
        self.btnFechamento.icon=ft.icons.MONEY_OFF_SHARP
        self.btnFechamento.icon_color = ft.colors.WHITE
        self.btnFechamento.height=50
        self.btnFechamento.on_click = lambda e: self.page.run_task(
            self.abreJanelaFechamentoCaixa
        )

        self._width = self.page.width
        self._cardWidth = int(self._width / 5) + 15
        self._mesaLayout = tuple(
            tuple(range(start, start + 4))
            for start in range(1, 101, 4)  # mesas 1 a 100
        )

        colWidth = int(self._width / 4) - 37

        self.tableMesas1 = ft.DataTable(
            border_radius=10,
            heading_row_color='#DCE9F8',
            heading_text_style=ft.TextStyle(
                color='#1E3A5F',
                weight=ft.FontWeight.BOLD,
                size=15
                ),
            heading_row_height=36,

            data_row_color=ft.colors.with_opacity(0.0, ft.colors.TRANSPARENT),
            data_text_style=ft.TextStyle(
                color=ft.colors.WHITE,
                size=16
            ),

            data_row_max_height=210,

            columns=[
                ft.DataColumn(ft.Text("Mesas", width=colWidth)),
                ft.DataColumn(ft.Text("Mesas", width=colWidth)),
                ft.DataColumn(ft.Text("Mesas", width=colWidth)),
                ft.DataColumn(ft.Text("Mesas", width=colWidth))
            ],
            rows=[],
            expand=1
        )

        # Nova Mesa

        self.tableNovaMesa = ft.DataTable(
            border=ft.border.all(2, ft.colors.BLUE_600),
            border_radius=10,
            vertical_lines=ft.BorderSide(1, ft.colors.BLUE_600),
            horizontal_lines=ft.BorderSide(1, ft.colors.BLUE_600),

            heading_row_color=ft.colors.BLUE_200,

            heading_text_style=ft.TextStyle(
                color=ft.colors.BLACK87, 
                font_family=ft.FontWeight.BOLD,
                size=16
            ),

            data_row_color='#2E3349',
            data_text_style=ft.TextStyle(
                color=ft.colors.WHITE70,
                size=16
            ),
            heading_row_height=40,
            data_row_max_height=80,

            columns=[
                ft.DataColumn(ft.Text("Mesas disponíveis", width=320))
            ],
            rows=[]
        )

        self.nomeMesaSelecionada = zTextInputCliente('Nome da mesa')
        self.nomeMesaSelecionada.width = 180
        self.nomeMesaSelecionada.max_length = 30

        self.btnMesaSelecionada = zDarkButton('Abrir Mesa X')
        self.btnMesaSelecionada.height=50,
        self.btnMesaSelecionada.width=110
        self.btnMesaSelecionada.on_click=lambda e: self.abreMesaSelecionada()
        
        contentMesaSelecionada = ft.Container(
            ft.Row([
                ft.Column(
                    controls=[self.nomeMesaSelecionada]
                ),
                ft.Column(
                    controls=[self.btnMesaSelecionada]
                )
            ]),
            alignment=ft.alignment.center,
            width=320
        )

        self.dlgNovaMesa = ft.AlertDialog(
            bgcolor=ft.colors.WHITE,
            adaptive=True,
            icon=ft.Icon(
                name=ft.icons.TABLE_RESTAURANT, 
                color=ft.colors.BLACK87
            ),
            content=ft.Column(
                controls=[self.tableNovaMesa],
                scroll=True
            ),
            on_dismiss=lambda e: self.dismissJanela()
        )

        self.dlgMesaSelecionada = ft.AlertDialog(
            bgcolor=ft.colors.WHITE,
            adaptive=True,
            icon=ft.Icon(
                name=ft.icons.TABLE_RESTAURANT, 
                color=ft.colors.BLACK87
            ),
            content=ft.Column(
                controls=[contentMesaSelecionada],
                scroll=True
            ),
            on_dismiss=lambda e: self.dismissJanela()
        )

        # Impressão de cozinha

        btnSelecionar = zIconButton()
        btnSelecionar.icon = ft.icons.CHECK
        btnSelecionar.icon_color = ft.colors.WHITE
        btnSelecionar.bgcolor = ft.colors.BLUE
        btnSelecionar.tooltip = 'Marcar / desmarcar todos os itens para a impressão'
        btnSelecionar.on_click = lambda e: self.marcaItensCozinha()

        btnEnviarCozinha = zButton('Enviar itens selecionados para cozinha')
        btnEnviarCozinha.height= 40
        btnEnviarCozinha.icon = ft.icons.FOOD_BANK
        btnEnviarCozinha.icon_color = ft.colors.WHITE
        btnEnviarCozinha.bgcolor = ft.colors.BLUE
        btnEnviarCozinha.on_click = lambda e: self.page.run_task(
            self.enviaPedidoCozinha,
            self.objHistorico.pedidoSelecionado.NUMERO_PEDIDO
        )

        self.tableImpressaoCozinha = ft.DataTable(
            border=ft.border.all(2, ft.colors.TRANSPARENT),
            border_radius=10,
            vertical_lines=ft.BorderSide(1, ft.colors.BLUE_600),
            horizontal_lines=ft.BorderSide(1, ft.colors.BLUE_600),

            heading_row_color=ft.colors.BLUE_200,

            heading_text_style=ft.TextStyle(
                color=ft.colors.BLACK87, 
                font_family=ft.FontWeight.BOLD,
                size=16
            ),

            data_row_color='#2E3349',
            data_text_style=ft.TextStyle(
                color=ft.colors.WHITE70,
                size=16
            ),
            heading_row_height=40,
            data_row_max_height=40,

            columns=[                
                ft.DataColumn(ft.Text("ID", width=60)),
                ft.DataColumn(ft.Text("Produto", width=500))
            ],
            rows=[]
        )

        self.dlgImpressaoCozinha = ft.AlertDialog(
            bgcolor=ft.colors.WHITE,
            adaptive=True,
            icon=ft.Icon(
                name=ft.icons.KITCHEN, 
                color=ft.colors.BLACK87
            ),
            content=ft.Column(
                controls=[
                    ft.Row([
                        ft.Column(
                            controls=[btnSelecionar],
                            width=120
                        ),
                        ft.Column(
                            controls=[btnEnviarCozinha],
                            width=300
                        )
                    ]),
                    ft.Row([
                        ft.Column(
                            controls=[self.tableImpressaoCozinha],
                            scroll=True
                        )
                    ])
            ]),
            on_dismiss=lambda e: self.dismissJanela()
        )

        h = int(self.page.height * .85)

        self.content1 = ft.Column(
            controls=[
                ft.Row([
                    ft.Column(
                        controls=[
                            lblFiltro,
                            self.txtFiltro
                        ],
                        width=260
                    ),
                    ft.Column(
                        controls=[
                            lblStatusMesa, 
                            self.comboStatusMesa
                        ]
                    ),
                    ft.Column(
                        controls=[
                            zLabel(''),
                            btnRefresh
                        ]
                    ),
                    ft.Column(
                        controls=[self.imgProcess],
                        width=40
                    ),
                    ft.Column(
                        controls=[
                            self.lblCountMesasConsumo,
                            self.lblCountMesasLivres
                        ]
                    ),
                    ft.Column(
                        controls=[zLabel('')],
                        width=40
                    ),
                    ft.Column(
                        controls=[zLabel(''), self.btnCaixa]
                    ),
                    ft.Column(
                        controls=[zLabel(''), self.btnFechamento]
                    ),
                    ft.Column(
                        controls=[zLabel(''), self.logo]
                    )
                ]),
                ft.Row([]),
                ft.Row([
                    ft.Column(
                        controls=[self.tableMesas1],
                        scroll=ft.ScrollMode.AUTO,
                        height=h,
                        expand=True
                    )
                ],
                expand=True,
                height=h
            )],
            scroll=ft.ScrollMode.AUTO,
            expand=True
        )

        self.focusItem = None

        self.objCaixa = None
        self.objHistorico = None
        self.objFechamento = None

        self.page.on_resized = lambda e: self.resizeTables()

class historicoPedido:
    def __init__(self, _mesa: mesa):
        self.dl = _mesa
        self.api = zionAPI()
        self.initControls()

    def dismissJanela(self):
        self.janelaAberta = False
        self.focusItemPagamento = ''
        self.cancelWaitNFCe = True

    def getOrigem(self) -> List[str]:
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}getOrigem',
            None
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result

            listResult = message.json()

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    def getStatusPedido(self) -> List[statusDePedido]:
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}getStatusPedido',
            None
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result

            listResult = [statusDePedido(**item) for item in message.json()]

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    def showProcessing(self):
        self.imgProcess.controls[0].visible = not self.imgProcess.controls[0].visible
        self.imgProcess.controls[0].update()

    async def getPedido(self, record: listaDeMesa) -> editPedido:

        filtro = filtroPedido(
            FILTRO=str(record.NUMERO_PEDIDO),
            ORIGEM='',
            STATUS=[]
        )

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}getPedido',
            filtro.__dict__
        )

        if result is None:
            self.dl.showAlert(f'Erro interno. Verifique se o servidor {self.api.url} está funcionando')

        listResult = []

        if result.status_code == 200:
            message = result

            dados = message.json()

            record = editPedido(**dados)

            record.ITEMS = [editItemPedido(**item) for item in record.ITEMS]
            record.PAGAMENTOS = [editPedidoPagamento(**item) for item in record.PAGAMENTOS]

            await self.exibePedido(record)

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    def deletaItemPedido(self, item: editItemPedido, idxRow: int):

        def fnYes(item1: editItemPedido):
            
            self.dl.page.close(confirm)

            result = self.api.makeRequest(
                'post',
                f'{self.api.url}deletaItemPedido',
                numeroItemPedido(
                    NUMERO_ITEM=item.NUMERO_ITEM
                ).__dict__
            )

            if result is None:
                self.dl.showAlert(f'Erro interno. Verifique se o servidor {self.api.url} está funcionando')
                return

            if result.status_code == 200:
                self.dl.page.run_task(
                    self.getPedido, self.pedidoSelecionado
                ).result()

                self.dl.atualizaListaDeMesas()

            elif result.status_code not in [200]:
                self.dl.showAlert(
                    f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                    )

        descricao = f'{item.DESCRICAO_PRODUTO[0:30]}...' if len(item.DESCRICAO_PRODUTO) > 30 else item.DESCRICAO_PRODUTO

        confirm = zAlert_YesNo(
            f'Confirma deletar o item\n[{descricao}]?',
            self.dl.page,
            fnYes,
            item
        )

        self.dl.page.open(confirm)

    def addItemPedido(self):
        idProduto = 0
        
        try:
            idProduto = int(self.comboProdutoPedido.value)
        except:
            self.dl.showAlert('Erro ao obter o produto a inserir')
            return

        qtde = 0

        try:
            qtde = int(self.txtQtdeItem.value)
        except:
            self.dl.showAlert('Qtde inválida')
            return
        
        if qtde <=0:
            self.dl.showAlert('Qtde inválida')
            return

        precoUnitario = 0.00

        try:
            precoUnitario = utils.toFloat(self.txtPrecoItem.value)
        except:
            self.dl.showAlert('Preço inválido')
            return

        if precoUnitario <= 0.00:
            self.dl.showAlert('Preço inválido')
            return

        record = itemPedido(
            NUMERO_ITEM=0,
            NUMERO_PEDIDO=self.pedidoSelecionado.NUMERO_PEDIDO,
            ID_PRODUTO=idProduto,
            CODIGO_PRODUTO= '',
            QTDE=qtde,
            PRECO_UNITARIO=precoUnitario,
            VALOR_TOTAL=round((precoUnitario * qtde), 2),
            ID_TRIBUTO=0,
            OBS_ITEM='',
            ID_ITEM_LOCAL=0,
            ID_TERMINAL=0
        )

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}addItem',
            record.__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        if result.status_code == 200:
            self.dl.page.run_task(
                self.getPedido, self.pedidoSelecionado
            ).result()

            self.txtQtdeItem.value = 1
            self.txtQtdeItem.update()
            self.setPrecoProdutoSelecionado()
            
            self.dl.atualizaListaDeMesas(
                self.txtFiltroProduto
            )
        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    async def get_Dados_Cliente_Endereco_Transporte(self, pedido: editPedido) -> Cliente_Endereco_Transporte:
        dados = Cliente_Endereco_Transporte(
            ID_CLIENTE=pedido.ID_CLIENTE,
            NOME_CLIENTE='',
            ID_ENDERECO=pedido.ID_ENDERECO,
            ENDERECO='',
            ID_TRANSPORTE=pedido.ID_TRANSPORTE,
            NOME_TRANSPORTE=''
        )

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}get_Dados_Cliente_Endereco_Transporte',
            dados.__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = None

        if result.status_code == 200:
            message = result.json()

            listResult = Cliente_Endereco_Transporte(**message)

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    async def exibePedido(self, pedido: editPedido):

        self.tableItemPedido.rows.clear()
        self.tableItemPedido.update()

        self.tableItemPedido.rows = [
            ft.DataRow(cells=[
                zTextCellHide(record.ID_PRODUTO),
                zTextCell(record.DESCRICAO_PRODUTO),
                zTextCell(record.QTDE),
                zTextCell(utils.currencyFormat(record.TOTAL)),
                zButtonDeleteItemPedido(
                    record,
                    self.deletaItemPedido,
                    idx
                    )
            ])

            for idx, record in enumerate(pedido.ITEMS)
        ]

        self.tableItemPedido.update()

        self.cbTipoAdicional.value = pedido.TIPO_ADICIONAL
        self.txtAdicionalPedido.value = pedido.VALOR_ADICIONAL
        self.txtDescontoPedido.value = pedido.VALOR_DESCONTO

        [
            item.update() for item in 
            [self.cbTipoAdicional, self.txtAdicionalPedido, self.txtDescontoPedido]
        ]

        dados = await self.get_Dados_Cliente_Endereco_Transporte(pedido)

        self.populateCombo(
            self.comboClientePedido,
            ft.dropdown.Option(
                key=dados.ID_CLIENTE,
                text=dados.NOME_CLIENTE
            )
        )

        self.populateCombo(
            self.comboEnderecoPedido,
            ft.dropdown.Option(
                key=dados.ID_ENDERECO,
                text=dados.ENDERECO
            )
        )

        self.populateCombo(
            self.comboTransportePedido,
            ft.dropdown.Option(
                key=dados.ID_TRANSPORTE,
                text=dados.NOME_TRANSPORTE
            )
        )

        self.txtDadosAdicionais.value = pedido.INFO_ADICIONAL
        self.txtDadosAdicionais.update()

        def cleanFilters(item):
            item.value = ''
            item.update()

        [
            cleanFilters(item) for item in 
            [self.txtFiltroCliente, self.txtFiltroEndereco, self.txtFiltroTransporte, self.txtFiltroProduto]
        ]

        self.somaItens()

        self.listaComboProduto = await self.get_Lista_de_Produtos()

        self.txtFiltroProduto.focus()

    def populateCombo(self, combo: ft.Dropdown, option: ft.dropdown.Option):
        combo.options.clear()
        combo.options.append(option)

        combo.value = option.key
        combo.update()

    def cancelaPedido(self, pedido: listaDeMesa):
        self.showProcessing()

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}cancelaPedido',
            pedido.__dict__
        )

        if result is None:
            self.dl.showAlert(f'Erro interno. Verifique se o servidor {self.api.url} está funcionando')
            return

        if result.status_code == 200:

            def getDtRow(row: ft.DataRow):
                retorno = row.cells[1].content.content.value == pedido.NUMERO_PEDIDO

                return row if retorno == True else None
            
            row = list(
                filter(lambda e: isinstance(e, ft.DataRow), [getDtRow(item) for item in self.tablePedido.rows])
            )[0]

            colStatus = row.cells[3]

            oldText = colStatus.content.content.value.split('\n')
            colStatus.content.content.bgcolor = ft.colors.WHITE
            colStatus.content.content.color = ft.colors.RED

            colStatus.content.content.value = '\n'.join((
                oldText[0],
                'Cancelado'
            ))

            row.update()

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )
            
        self.showProcessing()

    def getFiscalCliente(self, NUMERO_PEDIDO: int) -> fiscalCliente:

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}getFiscalCliente',
            filtroNumeroPedido(
                NUMERO_PEDIDO=NUMERO_PEDIDO
            ).__dict__
        )

        retorno = None

        if result is None:
            self.dl.showAlert(f'Erro interno. Verifique se o servidor {self.api.url} está funcionando')
            return

        if result.status_code == 200:
            message = result.json()

            retorno = fiscalCliente(**message)

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )
            
        return retorno

    def abaFiscal(self, record: listaDeMesa):
        self.dl.page.run_task(
            self.getPedido, record
        ).result()

        self.tabs.selected_index = 3
        self.tabs.update()

        fiscal = self.getFiscalCliente(record.NUMERO_PEDIDO)

        self.txtCPFNFCe.value = self.onlyDigits(
            fiscal.CPF
        )

        self.txtCPFNFCe.update()

        self.pedidoSelecionado = record

        self.preparaEmissaoNFce()

    def abaPagamentos(self, record: listaDeMesa):
        self.dl.page.run_task(
            self.getPedido, record
        ).result()

        self.tabs.selected_index = 2
        self.tabs.update()
        self.pedidoSelecionado = record

        self.listaPagamentos()

    async def get_Lista_de_Produtos(self) -> List[comboProduto]:
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}get_Lista_de_Produtos',
            None
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result.json()

            self.precoProdutoById = {}

            for item in message:
                idProduto = item.get('ID_PRODUTO', 0)

                try:
                    idProduto = int(idProduto)
                except:
                    idProduto = 0

                self.precoProdutoById[idProduto] = self.getPrecoDoProduto(item)

                listResult.append(
                    comboProduto(
                        ID_PRODUTO=idProduto,
                        CODIGO_PRODUTO=str(item.get('CODIGO_PRODUTO', '')),
                        CODIGO_EAN=str(item.get('CODIGO_EAN', '')),
                        DESCRICAO_PRODUTO=str(item.get('DESCRICAO_PRODUTO', ''))
                    )
                )

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    def getPrecoDoProduto(self, produto: dict) -> float:
        if not isinstance(produto, dict):
            return 0.00

        try:
            return round(utils.toFloat(produto.get('PRECO_BALCAO', 0.00)), 2)
        except:
            pass

        return 0.00

    def setPrecoProdutoSelecionado(self):
        idProduto = 0

        try:
            idProduto = int(self.comboProdutoPedido.value)
        except:
            pass

        preco = self.precoProdutoById.get(idProduto, 0.00)

        self.txtPrecoItem.value = round(preco, 2)
        self.txtPrecoItem.update()

    def getPrecoProduto(self, idProduto: int) -> float | None:
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}getPrecoProduto',
            filtroProduto(
                ID_PRODUTO=idProduto
            ).__dict__
        )

        if result is None:
            return None

        if result.status_code == 200:
            try:
                data = result.json()

                if isinstance(data[0], dict):
                    d = json.loads(data[0]['message'])
                    return round(utils.toFloat(d['PRECO_BALCAO']), 2)

                return round(utils.toFloat(data), 2)
            except:
                return None

        return None

    def onChangeProdutoPedido(self):
        idProduto = 0

        try:
            idProduto = int(self.comboProdutoPedido.value)
        except:
            self.setPrecoProdutoSelecionado()
            self.txtQtdeItem.focus()
            return

        preco = self.getPrecoProduto(idProduto)

        if preco is None:
            self.setPrecoProdutoSelecionado()
        else:
            self.precoProdutoById[idProduto] = preco
            self.txtPrecoItem.value = round(preco, 2)
            self.txtPrecoItem.update()

    async def filtra_Produto_Combo(self):
        filtro = self.txtFiltroProduto.value.strip()
        self.comboProdutoPedido.options.clear()

        if len(filtro) > 0:
            filtrados = utils.applyManyFilters_itemProduct(
                filtro.upper(),
                self.listaComboProduto
            )

            self.comboProdutoPedido.options = [
                ft.dropdown.Option(
                    key=f'{item.ID_PRODUTO}',
                    text=f'{item.DESCRICAO_PRODUTO}'
                    )
                for item in filtrados
            ]

            if len(filtrados) > 0:
                self.comboProdutoPedido.value = filtrados[0].ID_PRODUTO

        self.comboProdutoPedido.update()
        self.onChangeProdutoPedido()

    def tabChanged(self, e):
        self.cancelWaitNFCe = True 
        self.imgProcessNFCe.controls[0].visible = False
        self.imgProcessNFCe.controls[0].update()

        if e.data == '0':
            self.dl.page.run_task(
                self.getPedido, self.pedidoSelecionado
            ).result()

        elif e.data == '1':
            self.listaPagamentos()

        elif e.data == '2':
            self.preparaEmissaoNFce()

    def buscaCliente(self) -> List[comboCliente]:

        filtro = filtroCliente(
            FILTRO=self.txtFiltroCliente.value
        )

        if len(filtro.FILTRO.strip()) == 0:
            return

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}buscaCliente',
            filtro.__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result.json()

            listResult = [comboCliente(**item) for item in message]

            self.comboClientePedido.options.clear()

            [self.comboClientePedido.options.append(
                ft.dropdown.Option(
                    key=item.ID_CLIENTE,
                    text=', '.join((
                        item.NOME_CLIENTE,
                        f'Tel.: {item.TELEFONE_CLIENTE}'
                    ))
                ))
                for item in listResult]
            
            if len(listResult) > 0:
                self.comboClientePedido.value = listResult[0].ID_CLIENTE
                self.buscaEndereco()

            self.comboClientePedido.update()

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult
    
    def buscaEndereco(self) -> List[comboEndereco]:
        idCliente = 0

        try:
            idCliente = int(self.comboClientePedido.value)
        except:
            return []
        
        filtro = filtroEndereco(
            ID_CLIENTE=idCliente,
            FILTRO=self.txtFiltroEndereco.value
        )
        
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}buscaEndereco',
            filtro.__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result.json()

            listResult = [comboEndereco(**item) for item in message]

            self.comboEnderecoPedido.options.clear()

            [self.comboEnderecoPedido.options.append(
                ft.dropdown.Option(
                    key=item.ID_ENDERECO,
                    text=' '.join((
                        item.ENDERECO,
                        item.NUMERO_ENDERECO,
                        item.COMPLEMENTO_ENDERECO
                    ))
                ))
                for item in listResult]
            
            if len(listResult) > 0:
                self.comboEnderecoPedido.value = listResult[0].ID_ENDERECO

            self.comboEnderecoPedido.update()

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    def buscaTransporte(self) -> List[comboTransporte]:

        filtro = filtroTransporte(
            FILTRO=self.txtFiltroTransporte.value
        )

        if len(filtro.FILTRO.strip()) == 0:
            return
        
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}buscaTransporte',
            filtro.__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result.json()

            listResult = [comboTransporte(**item) for item in message]

            self.comboTransportePedido.options.clear()

            [self.comboTransportePedido.options.append(
                ft.dropdown.Option(
                    key=item.ID_TRANSPORTE,
                    text=item.NOME_TRANSPORTE
                ))
                for item in listResult]
            
            if len(listResult) > 0:
                self.comboTransportePedido.value = listResult[0].ID_TRANSPORTE

            self.comboTransportePedido.update()

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult
    
    def somaItens(self) -> float:
        soma = 0.00

        try:
            soma = sum([
                utils.toNumber(item.cells[3].content.content.value)
                    for item in self.tableItemPedido.rows
            ])
        except:
            pass

        self.lblSoma.value = f'Produtos: {utils.currencyFormat(soma)}'
        self.lblSoma.update()

        return soma

    def savePedido(self):

        dados = self.validaPedido()

        if dados is None:
            return

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}savePedido',
            dados.__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        if result.status_code == 200:
            self.dl.atualizaListaDeMesas()

            self.tabs.selected_index = 1
            self.listaPagamentos()
            self.tabs.update()

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )
 
    def validaPedido(self):
        idCliente = 0

        try:
            idCliente = int(self.comboClientePedido.value)
        except:
            self.dl.showAlert('Selecione o cliente antes de salvar')
            return
        
        idEndereco = 0

        try:
            idEndereco = int(self.comboEnderecoPedido.value)
        except:
            self.dl.showAlert('Selecione o endereço do cliente antes de salvar')
            return
        
        idTransporte = 0

        try:
            idTransporte = int(self.comboTransportePedido.value)
        except:
            pass
        
        vAdicional = 0

        try:    
            vAdicional = utils.toFloat(self.txtAdicionalPedido.value)
        except:
            self.dl.showAlert('Erro ao obter o valor do adicional')
            return

        vDesconto = 0

        try:    
            vDesconto = utils.toFloat(self.txtDescontoPedido.value)
        except:
            self.dl.showAlert('Erro ao obter o valor do desconto')
            return

        soma = self.somaItens()

        return dadosPedido(
            NUMERO_PEDIDO=self.pedidoSelecionado.NUMERO_PEDIDO,
            ID_CLIENTE=idCliente,
            ID_ENDERECO=idEndereco,
            ID_TRANSPORTE=idTransporte,
            TAXA_ENTREGA=0,
            ADICIONAL=vAdicional,
            DESCONTO=vDesconto,
            INFO_ADICIONAL=self.txtDadosAdicionais.value,
            TOTAL_PRODUTOS=soma,
            TIPO_ADICIONAL=self.cbTipoAdicional.value
        )

    def getTotalPedido(self, NUMERO_PEDIDO: int):

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}getTotalPedido',
            filtroNumeroPedido(
                NUMERO_PEDIDO=NUMERO_PEDIDO
            ).__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )
            
        retorno = 0.00

        if result.status_code == 200:
            message = result.json()

            retorno = TOTAL_PEDIDO(**message)

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return retorno

    def calculaRestanteAPagar(self, NUMERO_PEDIDO: int) -> float:
        totalAPagar = self.getTotalPedido(NUMERO_PEDIDO)

        self.btnConcluirPedido.style.bgcolor ='#D3D3D3'
        self.btnConcluirPedido.disabled = True
        self.btnConcluirPedido.update()

        totalPago = 0.00

        if len(self.tablePagamentos.rows) > 0:
            totalPago = sum([
                utils.toNumber(item.cells[2].content.content.value)
                  for item in self.tablePagamentos.rows
            ])

        self.lblTotalProdutos.value = f'Produtos: {utils.currencyFormat(totalAPagar.TOTAL_PRODUTOS)}'
        self.lblAdicional.value = f'Valor adicional: {utils.currencyFormat(totalAPagar.VALOR_ADICIONAL)}'
        self.lblDesconto.value = f'Desconto: {utils.currencyFormat(totalAPagar.VALOR_DESCONTO)}'

        APagar = (totalAPagar.TOTAL_PRODUTOS + totalAPagar.VALOR_ADICIONAL) - totalAPagar.VALOR_DESCONTO

        self.lblTotalAPagar.value = f'Total a pagar: {utils.currencyFormat(APagar)}'

        [item.update() for item in 
            [
            self.lblTotalProdutos,
            self.lblTotalProdutos,
            self.lblAdicional,
            self.lblDesconto,
            self.lblTotalAPagar
            ]
        ]

        restante = APagar - totalPago

        self.lblTroco.color='#2E3349'
        self.lblTroco.value = f'Troco: {utils.currencyFormat(0)}'
        self.VALOR_TROCO = 0.00

        if restante < 0.00:
            troco = restante * (-1)
            self.VALOR_TROCO = troco
            self.lblTroco.color=ft.colors.RED
            self.lblTroco.value = f'Troco: {utils.currencyFormat(troco)}'
            restante = 0

        self.lblTroco.update()

        self.lblRestante.color='#2E3349'

        if restante > 0.00:
            self.lblRestante.color=ft.colors.RED

        self.lblRestante.value = f'Total restante: {utils.currencyFormat(restante)}'
        self.lblRestante.update()

        if restante <= 0.00:
            self.btnConcluirPedido.disabled = False
            self.btnConcluirPedido.style.bgcolor='#000080'
            self.btnConcluirPedido.update()
            self.btnConcluirPedido.focus()

        if self.focusItemPagamento != 'txtValorPagoPedido':
            self.txtValorPagoPedido.value = round(restante, 2)
            self.txtValorPagoPedido.update()

        self.sugestaoPagamento = self.comboPagamento.value

        self.txtValorPagoPedido.focus()

        return restante

    def okPagamento(self) -> bool:
        selectedPayment = list(
            filter(lambda e: e.key == self.comboPagamento.value, self.comboPagamento.options)
        )

        if len(selectedPayment) == 0:
            self.dl.showAlert('Selecione uma forma de pagamento antes de registrar')
            self.comboPagamento.focus()
            return False

        return True

    def addItemPagamento(self):
        if not self.okPagamento():
            return

        descricaoForma = list(
            filter(lambda e: e.key == self.comboPagamento.value, self.comboPagamento.options)
        )[0].text

        rec = pagamentoPedido(
            NUMERO_PEDIDO=self.pedidoSelecionado.NUMERO_PEDIDO,
            ID_PAGAMENTO=0,
            ID_FORMA=int(self.comboPagamento.value),
            DESCRICAO_FORMA=descricaoForma,
            VALOR_PAGO=utils.toFloat(self.txtValorPagoPedido.value),
            CODIGO_AUTORIZACAO='',
            BANDEIRA='',
            DATA_AUTORIZACAO='01/01/1901 00:00'
        )

        ## superTEF

        fPags = [item.lower() for item in self.superTEF.formasPagto]

        if self.dl.prefs.TEF and rec.DESCRICAO_FORMA.lower() in fPags:
            respostaTEF = None

            try:
                self.btnConcluirPedido.text = 'Aguarde o pagamento pela maquininha...'
                self.btnConcluirPedido.update()

                respostaTEF = self.enviaPagamentoSuperTEF(
                    pedidoPagamento_SuperTEF(
                        NUMERO_PEDIDO=0,
                        FORMA_PAGTO=rec.DESCRICAO_FORMA,
                        VALOR_PAGO=rec.VALOR_PAGO
                    ),
                    False
                )
            except Exception as e:
                self.dl.showAlert(f"Erro de comunicação com o superTEF")
                return
            
            finally:
                self.btnConcluirPedido.text = 'Concluir / Fechar mesa'
                self.btnConcluirPedido.update()

            if isinstance(respostaTEF, payment_Response):

                if respostaTEF.payment_status == 4:
                    rec.CODIGO_AUTORIZACAO = f"{respostaTEF.payment_data.nsu}|{respostaTEF.payment_data.acquirer_cnpj}"
                    rec.BANDEIRA = respostaTEF.payment_data.brand
                    rec.DATA_AUTORIZACAO = self.getItemAutorizacaoTEF_DataAutorizacao(
                        respostaTEF.payment_data.authorization_date_time
                    )

                elif respostaTEF.payment_status == 5:
                    self.dl.showAlert('Erro no pagamento ou pagamento cancelado...')
                    return

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}addItemPagamento',
            rec.__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        if result.status_code == 200:
            self.listaPagamentos()
            self.dl.atualizaListaDeMesas(
                self.comboPagamento
                )

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    def enviaPagamentoSuperTEF(self, pagamento: pedidoPagamento_SuperTEF, offLine: bool) -> payment_Response | str | None:
        resposta = None

        pag = payment_SuperTEF()

        envio = pag.solicitaPagamento(
            pag=pagamento,
            terminal=self.superTEF
            )

        sec = 0

        if offLine:
            return envio

        while True:
            resposta = pag.getRespostaPagamento(envio)

            if any([item for item in [4, 5] if resposta.payment_status == item]):
                break

            time.sleep(4)
            sec += 2

            if sec > 60:
                break

        return resposta

    def getItemAutorizacaoTEF_DataAutorizacao(self, authorization_date_time: str | None) -> str:        

        if authorization_date_time is None:
            return '01/01/1901 00:00'
                
        DATA_AUTORIZACAO= utils.toDateTimeFormatZion(authorization_date_time)

        if len(DATA_AUTORIZACAO) == 0:
            try:
                DATA_AUTORIZACAO = datetime.fromisoformat(authorization_date_time.replace("Z", "+00:00"))
                DATA_AUTORIZACAO = datetime.strftime(DATA_AUTORIZACAO, "%d/%m/%Y %H:%M")
            except:
                DATA_AUTORIZACAO = "01/01/1901 00:00"
        
        return DATA_AUTORIZACAO
    
    def deleteItemPagamento(self, ID_PAGAMENTO: int):

        def confirmDelete(ID_PAGAMENTO: int):
            result = self.api.makeRequest(
                'post',
                f'{self.api.url}deleteItemPagamento',
                filtroIDPagamento(
                    ID_PAGAMENTO=ID_PAGAMENTO
                ).__dict__
            )

            if result is None:
                self.dl.showAlert(
                    f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                    )
                
            if result.status_code == 200:
                self.listaPagamentos()
                self.dl.atualizaListaDeMesas()

            elif result.status_code not in [200]:
                self.dl.showAlert(
                    f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                    )

        d1 = zAlert_YesNo_Pagamento(
            'Confirma deletar esse pagamento?',
            self.dl.page,
            confirmDelete,
            ID_PAGAMENTO
        )

        self.dl.page.open(d1)

    def getListaDePagamentos(self) -> List[pagamentoPedido]:

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}listaPagamentos',
            filtroNumeroPedido(
                NUMERO_PEDIDO=self.pedidoSelecionado.NUMERO_PEDIDO
            ).__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )
            
        retorno = None

        if result.status_code == 200:
            message = result.json()

            retorno = [pagamentoPedido(**item) for item in message]

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return retorno

    def listaPagamentos(self):

        lista = self.getListaDePagamentos()

        rows = [ft.DataRow(cells=[
            zTextCell(rec.ID_FORMA, 20),
            zTextCell(rec.DESCRICAO_FORMA, 115),
            zValueCell(utils.currencyFormat(rec.VALOR_PAGO)),
            zTextCell(rec.CODIGO_AUTORIZACAO.replace('None', ''), 65),
            zButtonDeletePagamentoPedido(
                self.deleteItemPagamento,
                rec.ID_PAGAMENTO
            )])

            for rec in lista]

        self.tablePagamentos.rows = rows
        self.tablePagamentos.update()

        restante = self.calculaRestanteAPagar(self.pedidoSelecionado.NUMERO_PEDIDO)

        self.txtValorPagoPedido.value = round(restante, 2)
        self.txtValorPagoPedido.update()

        self.txtValorPagoPedido.focus()

    def listaFormaPagto(self) -> List[listaFormaPagto]:
        lista = []

        try:
            cx = apiCaixa()
            lista = cx.listFormaPagto(
                filtroFormaPagto(
                    NOME=""
                )
            )

        except Exception as ex:
            self.dl.showAlert(ex.args[0])

        return lista

    def concluiPagamentos(self):

        restante = self.calculaRestanteAPagar(
            self.pedidoSelecionado.NUMERO_PEDIDO    
        )

        if restante > 0.00:
            self.dl.showAlert('Total de pagamento(s) insuficiente para concluir')
            return

        numeroPedido = self.pedidoSelecionado.NUMERO_PEDIDO
        emiteFiscal = self.impressaoFiscal.value

        dados = conclusaoPagamento(
            NUMERO_PEDIDO=numeroPedido,
            IMPRESSAO=self.impressaoNaoFiscal.value,
            # Sempre False: o backend, ao receber FISCAL=True, grava um
            # registro PROCESSADO=1 em tb_pedido_nfe que o app C# fica
            # vigiando e tenta emitir por conta própria — conflitando com a
            # emissão via Zeus feita abaixo. A emissão fiscal agora é
            # inteiramente local (emiteNFCe_Zeus), só grava em tb_pedido_nfe
            # quando a NFC-e já está autorizada de verdade (PROCESSADO=10).
            FISCAL=False,
            NUMERO_IMPRESSORA=int(self.comboNumeroImpressora.value)
        )

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}concluiPagamento',
            dados.__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        if result.status_code == 200:
            self.dl.page.close(self.dlgPedidos)
            self.dl.atualizaListaDeMesas()

            if emiteFiscal:
                self.emiteNFCe_Zeus(numeroPedido)

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    def emiteNFCe_Zeus(self, numeroPedido: int):
        self.imgProcessNFCe.controls[0].visible = True
        self.imgProcessNFCe.controls[0].update()

        self.lbl_Status_NFCe.value = 'Aguarde a emissão da NFC-e...'
        self.lbl_Status_NFCe.update()

        try:
            emissao = NFCeZeus(
                self.dl,
                numeroPedido
                )

            emissao.emitirImprimirNFe()

            del emissao
        except Exception as ex:
            mensagem = str(ex.args[0]) if ex.args else str(ex)
            self.dl.showAlert(mensagem)
        finally:
            # Só esconde o spinner — a mensagem final (autorizada/erro,
            # gravada por NFCeZeus.message() em lbl_Status_NFCe) fica na
            # tela, igual ao comportamento do PDV.
            self.imgProcessNFCe.controls[0].visible = False
            self.imgProcessNFCe.controls[0].update()

    def showProcessingNFCe(self):
        self.imgProcessNFCe.controls[0].visible = not self.imgProcessNFCe.controls[0].visible
        self.imgProcessNFCe.controls[0].update()

        if not self.imgProcessNFCe.controls[0].visible:
            self.lbl_Status_NFCe.value = ''
            self.lbl_Status_NFCe.update()

    def preparaEmissaoNFce(self):
        totalPedido = self.getTotalPedido(
            self.pedidoSelecionado.NUMERO_PEDIDO
        ).TOTAL_PEDIDO

        self.lblTotalPedidoNFCe.value = f'Total do pedido: {utils.currencyFormat(totalPedido)}'
        self.lblTotalPedidoNFCe.update()

        fiscalCliente = self.getFiscalCliente(
            self.pedidoSelecionado.NUMERO_PEDIDO
        )

        self.txtCPFNFCe.value = fiscalCliente.CPF
        self.txtCPFNFCe.update()

        if self.imgProcessNFCe.controls[0].visible:
            self.showProcessingNFCe()
            self.cancelWaitNFCe = True

        self.dl.page.run_task(
            self.listItensParaNFe
        ).result()

        self.lbl_Status_NFCe.value = ""
        self.lbl_Status_NFCe.update()
        self.NFCeIcon.visible = False
        self.NFCeIcon.update()

    async def listTributo(self):

        cx = apiCaixa()
        self.Tributos = await cx.listTributo()

    async def listItensParaNFe(self):

        cx = apiCaixa()

        lista = await cx.listItensParaNFe(
            filtroNumeroPedido(
                NUMERO_PEDIDO=self.pedidoSelecionado.NUMERO_PEDIDO
            )
        )

        tributos = await cx.listTributo()

        self.tableItemsNFCe.rows = [
            ft.DataRow(
                cells=[
                    zTextCell(item.DESCRICAO_PRODUTO),
                    zNumberCell(int(item.QTDE)),
                    zValueCell(utils.currencyFormat(item.PRECO)),
                    zValueCell(utils.currencyFormat(item.TOTAL)),
                    zComboTributoCell(
                        tributos, 
                        itemTributo(
                            NUMERO_ITEM=item.NUMERO_ITEM,
                            ID_TRIBUTO=item.ID_TRIBUTO
                        ),
                        cx.setTributoItemPedido
                    )
                ]
            )
            for item in lista
        ]

        self.tableItemsNFCe.update()

    def onlyDigits(self, value: str) -> str:
        nums = [str(i) for i in list(range(0, 10))]

        retorno = [i for i in value if i in nums]

        return ''.join((retorno))

    def emiteNFCe(self):
        # Aba manual de emissão de NFC-e: mesmo motor Zeus usado depois de
        # concluiPagamentos(), só que disparado na mão (ex.: pedido que não
        # emitiu automaticamente, ou que precisa de um CPF que não foi
        # informado na hora da venda).
        digits = self.onlyDigits(
            self.txtCPFNFCe.value
        )

        if len(digits) > 0:
            if len(digits) not in [11, 14]:
                self.dl.showAlert('CPF / CNPJ inválido')
                return

        numeroPedido = self.pedidoSelecionado.NUMERO_PEDIDO

        if len(digits) > 0:
            result = self.api.makeRequest(
                'post',
                f'{self.api.url}atualizaCpfNFCe',
                emissaoNFCe(NUMERO_PEDIDO=numeroPedido, CPF=digits).__dict__
            )

            if result is None:
                self.dl.showAlert(
                    f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                    )
                return

            if result.status_code != 200:
                self.dl.showAlert(
                    f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                    )
                return

        self.emiteNFCe_Zeus(numeroPedido)

    async def checaEmissaoNFCe(self, NUMERO_PEDIDO: int):

        if self.cancelWaitNFCe == True:
            self.lbl_Status_NFCe.value = ''
            self.lbl_Status_NFCe.update()
            self.NFCeIcon.visible = False
            self.NFCeIcon.update()

            return

        dados = filtroNumeroPedido(
            NUMERO_PEDIDO=NUMERO_PEDIDO
        )

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}checaEmissaoNFCe',
            dados.__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        if result.status_code == 200:
            message = result.json()

            data = NFCe_Processada(**message)

            if 'NF-e emitida' in data.MENSAGEM:
                self.showProcessingNFCe()
                self.lbl_Status_NFCe.value = f"Autorizada: {data.DATA_AUTORIZACAO}"
                self.lbl_Status_NFCe.update()

                self.NFCeIcon.name = ft.icons.DONE
                self.NFCeIcon.visible = True
                self.NFCeIcon.update()

            elif len(data.PROTOCOLO_AUTORIZACAO) == 0 and 'Aguardando resposta' not in data.MENSAGEM:
                self.showProcessingNFCe()

                self.lbl_Status_NFCe.value = f'Erro: {data.MENSAGEM}'
                self.lbl_Status_NFCe.update()

                self.NFCeIcon.name = ft.icons.ERROR
                self.NFCeIcon.visible = True
                self.NFCeIcon.update()

            elif data.MENSAGEM == 'Aguardando resposta':

                self.timeoutNFCe += 0.5

                self.lbl_Status_NFCe.value = f'Aguardando resposta...{int(self.timeoutNFCe)}'
                self.lbl_Status_NFCe.update()

                self.NFCeIcon.visible = False
                self.NFCeIcon.update()

                time.sleep(.5)

                await self.checaEmissaoNFCe(NUMERO_PEDIDO)

        elif result.status_code not in [200]:
            self.showProcessingNFCe()
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

    async def hImprimePedido(self, NUMERO_PEDIDO: int):

        await self.imprimePedido(
            filtroPedido(
                FILTRO=str(NUMERO_PEDIDO),
                ORIGEM='',
                STATUS=[]
            ),
            IMPRESSAO_PEDIDO(
                NUMERO_PEDIDO=NUMERO_PEDIDO,
                IMPRESSAO_NAO_FISCAL=1,
                IMPRESSAO_FISCAL=0,
                NUMERO_VIAS=self.dl.prefs.NUMERO_VIAS_IMPRESSAO_ZE
            )
        )

    def imprimePreConta(self, NUMERO_PEDIDO: int):
        self.savePedido()

        desconto = 0.00

        try:
            desconto = float(self.txtDescontoPreConta.value)
        except:
            pass

        adicional = 0.00
        self.cbTipoAdicional

        try:
            adicional = float(self.txtAdicionalPedido.value)

            if self.cbTipoAdicional.value == f'% geral':
                adicional = round((
                    self.getTotalPedido(NUMERO_PEDIDO).TOTAL_PRODUTOS * float(self.txtAdicionalPedido.value)
                    ) / 100, 2)    
        except:
            pass

        self.dl.page.run_task(
            self.dl.imprimePreConta, NUMERO_PEDIDO, adicional, desconto
        ).result()

    def initControls(self):
        self.cancelWaitNFCe = True
        self.sugestaoPagamento = None
        self.lbl_Status_NFCe = None
        self.focusItemPagamento = ''
        self.Tributos = []

        self.imgProcess = ft.Row(
            [ft.CupertinoActivityIndicator(
                radius=25,
                color=ft.colors.BLACK,
                animating=True,
                visible=False
            )],
            alignment=ft.MainAxisAlignment.CENTER
        )

        self.imgProcessNFCe = ft.Row(
            [ft.CupertinoActivityIndicator(
                radius=25,
                color=ft.colors.BLACK,
                animating=True,
                visible=False
            )],
            alignment=ft.MainAxisAlignment.CENTER
        )

        def onFocusItem(e):

            if isinstance(e.control, ft.Dropdown):
                self.focusItemPagamento = 'comboOrigem'

            try:
                self.dl.focusItem = e.control.name
            except:
                pass

        fileSuperTEF = "cfg/superTEF.json"

        if not os.path.exists(fileSuperTEF):
            with open(fileSuperTEF, "w", encoding="utf-8") as fi:
                fi.write(
                    json.dumps(
                        superTEF_Client(
                            cliente_chave="",
                            pos_id=0,
                            formasPagto=[]
                        ).__dict__
                    )
                )

        with open(fileSuperTEF, "r", encoding="utf-8") as fi:
            content = fi.read()

        self.superTEF = superTEF_Client(**json.loads(content))

        self.pedidoSelecionado = None

        contentDetalhe = self.tabEdicaoPedido(onFocusItem)
        contentPagamentos = self.tabPagamentos(onFocusItem)
        contentNFCe = self.tabEmissaoNFCe(onFocusItem)

        _heightTabs = int(self.dl.page.height * .95)

        self.tabs = ft.Tabs(
            selected_index=0,
            animation_duration=200,
            width=1300,
            height=_heightTabs,
            indicator_border_radius=ft.border_radius.all(16),
            indicator_color='#2563EB',
            indicator_thickness=4,
            label_text_style=ft.TextStyle(
                size=18,
                weight=ft.FontWeight.W_600
            ),
            label_color='#0F172A',
            unselected_label_color='#475569',
            on_change=self.tabChanged,
            tabs=[
                ft.Tab(
                    text="Edição de pedido",
                    content=contentDetalhe
                ),
                ft.Tab(
                    text="Pagamentos",
                    content=contentPagamentos
                ),
                ft.Tab(
                    text="NFC-e /  NF-e",
                    content=contentNFCe
                )
            ],
            expand=1
        )

        self.dlgPedidos = ft.AlertDialog(
            bgcolor='#EAF2FD',
            adaptive=True,
            icon=ft.Icon(
                name=ft.icons.VIEW_LIST, 
                color='#1E3A5F'
            ),
            content=ft.Container(
                padding=12,
                border=ft.border.all(1, '#BFDBFE'),
                border_radius=16,
                bgcolor='#E6EEF8',
                content=ft.Column(
                    controls=[self.tabs],
                    scroll=False,
                    height=540
                )
            ),
            on_dismiss=lambda e: self.dismissJanela()
        )

    def tabEdicaoPedido(self, onFocusItem: any) -> ft.Row:

        self.listaComboProduto = []
        self.precoProdutoById = {}

        lblFiltroProduto = zLabelEditPedido('Filtro de produto')
        self.txtFiltroProduto = zTextInputPagamento('')
        self.txtFiltroProduto.width = 275
        self.txtFiltroProduto.on_focus = onFocusItem
        self.txtFiltroProduto.name = 'txtFiltroProduto'
        self.txtFiltroProduto.on_change = lambda e: self.dl.page.run_task(
            self.filtra_Produto_Combo
        )

        widthItems = 560
        
        lblQtdeItem = zLabelEditPedido('Qtde.')
        self.txtQtdeItem = zValueInput('')
        self.txtQtdeItem.width = 100
        self.txtQtdeItem.name='txtQtdeItem'
        self.txtQtdeItem.value = 1
        self.txtQtdeItem.on_focus = onFocusItem

        lblPrecoItem = zLabelEditPedido('Preço')
        self.txtPrecoItem = zValueInput('')
        self.txtPrecoItem.width = 110
        self.txtPrecoItem.name='txtPrecoItem'
        self.txtPrecoItem.value = 0
        self.txtPrecoItem.on_focus = onFocusItem

        self.comboProdutoPedido = ft.Dropdown(
            options=[],
            bgcolor=ft.colors.WHITE,
            color='#1E293B',
            width=widthItems - 270,
            border_width = 1,
            border_color="#12171F",
            on_focus=onFocusItem,
            on_change=lambda e: self.onChangeProdutoPedido(),
            focused_border_color='#2563EB',
            focused_bgcolor=ft.colors.WHITE,
            focused_color='#1E293B'
            )
        self.comboProdutoPedido.name = 'comboProdutoPedido'

        self.btnAddItem = zIconButton()
        self.btnAddItem.icon = ft.icons.ADD
        self.btnAddItem.bgcolor = '#2563EB'
        self.btnAddItem.icon_color = ft.colors.WHITE
        self.btnAddItem.name = 'btnAddItem'
        self.btnAddItem.on_focus = onFocusItem
        self.btnAddItem.on_click = lambda e: self.addItemPedido()

        widthProduto = 100

        self.tableItemPedido  = ft.DataTable(
            border=ft.border.all(1, '#BFDBFE'),
            border_radius=10,
            vertical_lines=ft.BorderSide(1, '#DBEAFE'),
            horizontal_lines=ft.BorderSide(1, '#DBEAFE'),
            heading_row_color='#DCE9F8',
            heading_row_height=45,
            heading_text_style=ft.TextStyle(
                color='#1E3A5F',
                weight=ft.FontWeight.BOLD,
                size=16
            ),
            data_row_color='#F8FAFC',
            data_text_style=ft.TextStyle(
                color='#1E293B',
                size=16
            ),
            width=widthItems,
            columns=[
                ft.DataColumn(ft.Text(''), visible=False),
                ft.DataColumn(ft.Text("Produto")),
                ft.DataColumn(ft.Text("Qtde")),
                ft.DataColumn(ft.Text("Total")),
                ft.DataColumn(ft.Text(''))
            ],
            rows=[]
        )

        self.lblSoma = zLabelEditPedido(f'Soma: {utils.currencyFormat(0)}')
        self.lblSoma.style = ft.TextStyle(
            size=26,
            weight=ft.FontWeight.BOLD,
            color=ft.colors.BLACK
        )

        _height1 = int(self.dl.page.height * .35)

        colItensPedido = ft.Column(
            controls=[
                ft.Container(
                    bgcolor=ft.colors.WHITE,
                    border=ft.border.all(1, '#DBEAFE'),
                    border_radius=12,
                    padding=8,
                    content=self.tableItemPedido
                )
            ],
            scroll=ft.ScrollMode.ALWAYS,
            height=_height1
        )

        detalhe1 = ft.Column(
            controls=[
                ft.Row([
                    ft.Column(
                        controls=[
                            lblFiltroProduto,
                            ft.Row([
                                ft.Column(
                                    controls=[self.txtFiltroProduto]
                                ),
                                ft.Column(
                                    controls=[zLabel('')],
                                    width=90
                                ),
                                ft.Column(
                                    controls=[lblQtdeItem],
                                    alignment=ft.CrossAxisAlignment.CENTER
                                ),
                                ft.Column(
                                    controls=[lblPrecoItem],
                                    alignment=ft.CrossAxisAlignment.END
                                )
                            ]),
                            ft.Row([
                                ft.Column(
                                    controls=[self.comboProdutoPedido]
                                ),
                                ft.Column(
                                    controls=[self.txtQtdeItem]
                                ),
                                ft.Column(
                                    controls=[self.txtPrecoItem]
                                ),
                                ft.Column(
                                    controls=[self.btnAddItem]
                                )
                            ])
                        ],
                        width=widthItems
                    ), ft.Column(
                        controls=[]
                    )]
                ),
                ft.Row([
                    ft.Column(
                        controls=[colItensPedido]
                    )
                ]),
                ft.Row([
                    ft.Column(
                        controls=[zLabel('')],
                        width=300
                    ),
                    ft.Column(
                        controls=[self.lblSoma]
                    )
                ])
            ])

        self.txtFiltroCliente = zTextInputPagamento('Filtro de cliente')
        self.txtFiltroCliente.width = 150
        self.txtFiltroCliente.on_focus = onFocusItem
        self.txtFiltroCliente.name = 'txtFiltroCliente'
        self.txtFiltroCliente.on_change = lambda e: self.buscaCliente()

        widthCombo = widthItems - 280

        self.comboClientePedido = ft.Dropdown(
            options=[],
            bgcolor=ft.colors.WHITE,
            color='#1E293B',
            width=widthCombo,
            border_width = 1,
            border_color='#94A3B8',
            on_focus=onFocusItem,
            focused_border_color='#2563EB',
            focused_bgcolor=ft.colors.WHITE,
            focused_color='#1E293B',
            on_change=lambda e: self.buscaEndereco()
            )

        # lblFiltroEndereco removido
        self.txtFiltroEndereco = zTextInputPagamento('Filtro de endereço')
        self.txtFiltroEndereco.width = 150
        self.txtFiltroEndereco.on_focus = onFocusItem
        self.txtFiltroEndereco.name = 'txtFiltroEndereco'
        self.txtFiltroEndereco.on_change = lambda e: self.buscaEndereco()

        self.comboEnderecoPedido = ft.Dropdown(
            options=[],
            bgcolor=ft.colors.WHITE,
            color='#1E293B',
            width=widthCombo,
            border_width = 1,
            border_color='#94A3B8',
            on_focus=onFocusItem,
            focused_border_color='#2563EB',
            focused_bgcolor=ft.colors.WHITE,
            focused_color='#1E293B'
            )

        # lblFiltroTransporte removido
        self.txtFiltroTransporte = zTextInputPagamento('Filtro de transporte')
        self.txtFiltroTransporte.width = 150
        self.txtFiltroTransporte.on_focus = onFocusItem
        self.txtFiltroTransporte.name = 'txtFiltroTransporte'
        self.txtFiltroTransporte.on_change = lambda e: self.buscaTransporte()

        self.comboTransportePedido = ft.Dropdown(
            options=[],
            bgcolor=ft.colors.WHITE,
            color='#1E293B',
            width=widthCombo,
            border_width = 1,
            border_color='#94A3B8',
            on_focus=onFocusItem,
            focused_border_color='#2563EB',
            focused_bgcolor=ft.colors.WHITE,
            focused_color='#1E293B'
            )

        # valores

        lblAdicional = zLabelEditPedido('Valor adicional')
        lblDesconto = zLabelEditPedido('Desconto')
        lblTipoAdicional = zLabelEditPedido('Adicional')
        lblDadosAdicionais = zLabelEditPedido('Dados adicionais')

        self.txtDescontoPedido = zValueInput('')
        self.txtDescontoPedido.name='txtDescontoPedido'
        self.txtDescontoPedido.value = 0
        self.txtDescontoPedido.width = 140
        self.txtDescontoPedido.on_focus = onFocusItem

        self.txtAdicionalPedido = zValueInput('')
        self.txtAdicionalPedido.name='txtAdicionalPedido'
        self.txtAdicionalPedido.value = 0
        self.txtAdicionalPedido.width = 140
        self.txtAdicionalPedido.on_focus = onFocusItem

        self.cbTipoAdicional = ft.Dropdown(
            bgcolor=ft.colors.WHITE,
            color='#1E293B',
            width=140,
            border_width = 1,
            border_color='#94A3B8',
            on_focus=onFocusItem,
            focused_border_color='#2563EB',
            focused_bgcolor=ft.colors.WHITE,
            focused_color='#1E293B',
            value=f'% geral',
            on_change=lambda e: self.calculaRestanteAPagar(self.pedidoSelecionado.NUMERO_PEDIDO),
            options=[
                ft.dropdown.Option(key=f'% geral',text=f'% geral'),
                ft.dropdown.Option(key=f'Valor geral',text=f'Valor geral')
                ]
            )

        self.txtDadosAdicionais = zTextInputPagamento('')
        self.txtDadosAdicionais.width = 560
        self.txtDadosAdicionais.on_focus = onFocusItem
        self.txtDadosAdicionais.name = 'txtDadosAdicionais'

        btnStyle5 = ft.ButtonStyle(
            text_style=ft.TextStyle(
                size=18
            ),
            bgcolor='#2563EB',
            color=ft.colors.WHITE
        )

        self.btnSave = zButton('Salvar')
        self.btnSave.icon = ft.icons.SAVE
        self.btnSave.style = btnStyle5
        self.btnSave.width = 125
        self.btnSave.name = 'btnSave'
        self.btnSave.on_focus = onFocusItem
        self.btnSave.on_click = lambda e: self.savePedido()
        self.btnSave.icon_color = ft.colors.WHITE

        self.btnPreConta = zButton('Imprimir Pré-conta')
        self.btnPreConta.icon = ft.icons.LIST
        self.btnPreConta.style = btnStyle5
        self.btnPreConta.width = 205
        self.btnPreConta.name = 'btnPreConta'
        self.btnPreConta.on_focus = onFocusItem
        self.btnPreConta.on_click = lambda e: self.imprimePreConta(
            self.pedidoSelecionado.NUMERO_PEDIDO
            )
        self.btnPreConta.icon_color = ft.colors.WHITE

        self.btnEnviarCozinha = zButton('Enviar p/ cozinha')
        self.btnEnviarCozinha.icon = ft.icons.FOOD_BANK
        self.btnEnviarCozinha.style = btnStyle5
        self.btnEnviarCozinha.width = 205
        self.btnEnviarCozinha.name = 'btnEnviarCozinha'
        self.btnEnviarCozinha.on_focus = onFocusItem
        self.btnEnviarCozinha.icon_color = ft.colors.WHITE
        self.btnEnviarCozinha.on_click = lambda e: self.dl.page.run_task(
            self.dl.abreJanelaImpressaoCozinha,
            filtroNumeroPedido(
                NUMERO_PEDIDO=self.pedidoSelecionado.NUMERO_PEDIDO
            )
        )

        _heightItemtab = int(self.dl.page.height * .55)

        detalhe2 = ft.Column(
            spacing=3,
            controls=[
                ft.Row([
                    self.txtFiltroCliente,
                    self.comboClientePedido
                ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Row([
                    self.txtFiltroEndereco,
                    self.comboEnderecoPedido
                ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Row([
                    self.txtFiltroTransporte,
                    self.comboTransportePedido
                ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Row([
                    ft.Column(
                        controls=[lblTipoAdicional, self.cbTipoAdicional]
                    ),
                    ft.Column(
                        controls=[lblAdicional, self.txtAdicionalPedido]
                    ),
                    ft.Column(
                        controls=[lblDesconto, self.txtDescontoPedido]
                    )
                ]),
                ft.Row([
                    ft.Column(
                        controls=[lblDadosAdicionais, self.txtDadosAdicionais],
                        height=65
                    )
                ]),
                ft.Row([
                    ft.Column(
                        controls=[zLabel(''), self.btnEnviarCozinha]
                    ),
                    ft.Column(
                        controls=[zLabel(''), self.btnPreConta]
                    ),
                    ft.Column(
                        controls=[zLabel(''), self.btnSave]
                    )
                ])
            ]
        )

        detail = ft.Row([
            ft.Container(
                content=ft.Column(controls=[detalhe1]),
                bgcolor='#EEF3FA',
                border=ft.border.all(1, '#DBEAFE'),
                border_radius=16,
                padding=8,
                expand=1
            ),
            ft.Container(
                content=ft.Column(controls=[detalhe2]),
                bgcolor='#EEF3FA',
                border=ft.border.all(1, '#DBEAFE'),
                border_radius=16,
                padding=8,
                expand=1
            )],
            height=_heightItemtab
        )

        return detail

    def tabPagamentos(self, onFocusItem: any) -> ft.Row:

        lblFormaPagto = zLabelEditPedido('Forma de pagmento')
        lblValorPago = zLabelEditPedido('Valor a ser pago')
        lblSave = zLabelEditPedido('Fé')
        lblSave.color = ft.colors.TRANSPARENT

        self.txtValorPagoPedido = zValueInput('')
        self.txtValorPagoPedido.name='txtValorPagoPedido'
        self.txtValorPagoPedido.on_focus = onFocusItem
        
        btnSalvarPagamento = zIconButton()
        btnSalvarPagamento.icon = ft.icons.SAVE
        btnSalvarPagamento.bgcolor = ft.colors.BLUE
        btnSalvarPagamento.on_click=lambda e: self.addItemPagamento()

        listaPagamento = self.listaFormaPagto()

        self.comboPagamento = ft.Dropdown(
            options=[
                ft.dropdown.Option(
                    key=f'{item.ID_FORMA}',
                    text=f'{item.DESCRICAO_FORMA}'
                    )
                for item in listaPagamento
                ],
            bgcolor=ft.colors.WHITE,
            color='#1E293B',
            width=300,
            border_width = 1,
            border_color='#94A3B8',
            on_change=lambda e: self.calculaRestanteAPagar(
                self.pedidoSelecionado.NUMERO_PEDIDO
                ),
            on_focus=onFocusItem,
            focused_border_color='#2563EB',
            focused_bgcolor=ft.colors.WHITE,
            focused_color='#1E293B'
            )

        if len(listaPagamento) > 0:
            rec = listaPagamento[0]
            self.comboPagamento.value = f'{rec.ID_FORMA}'

        self.tablePagamentos = ft.DataTable(
            border=ft.border.all(1, '#BFDBFE'),
            border_radius=10,
            vertical_lines=ft.BorderSide(1, '#DBEAFE'),
            horizontal_lines=ft.BorderSide(1, '#DBEAFE'),
            heading_row_color='#DCE9F8',
            heading_row_height=35,
            heading_text_style=ft.TextStyle(
                color='#1E3A5F',
                weight=ft.FontWeight.BOLD,
                size=16
                ),

            data_row_color='#F8FAFC',
            data_text_style=ft.TextStyle(
                color='#1E293B',
                size=16,
                weight=ft.FontWeight.BOLD
            ),

            columns=[
                ft.DataColumn(ft.Text("ID", width=20)),
                ft.DataColumn(ft.Text("Pagamento", width=115)),
                ft.DataColumn(ft.Text("Valor pago", width=90)),
                ft.DataColumn(ft.Text("Aut.", width=65)),
                ft.DataColumn(ft.Text('', width=5))
            ],
            rows=[]
        )

        colPagamentos = ft.Column(
            controls=[
                ft.Container(
                    bgcolor=ft.colors.WHITE,
                    border=ft.border.all(1, '#DBEAFE'),
                    border_radius=12,
                    padding=8,
                    content=self.tablePagamentos
                )
            ],
            scroll=ft.ScrollMode.ALWAYS,
            height=int(self.dl.page.height * .40)
        )

        style1 = ft.TextStyle(
            size=26,
            weight=ft.FontWeight.BOLD,
            color=ft.colors.BLACK
        )

        self.lblTotalProdutos = zLabelEditPedido(f'Produtos: {utils.currencyFormat(0)}')
        self.lblTotalProdutos.style = style1

        self.lblAdicional = zLabelEditPedido(f'Valor adicional: {utils.currencyFormat(0)}')
        self.lblAdicional.style = style1

        self.lblDesconto = zLabelEditPedido(f'Desconto: {utils.currencyFormat(0)}')
        self.lblDesconto.style = style1

        self.lblTotalAPagar = zLabelEditPedido(f'Total a pagar: {utils.currencyFormat(0)}')
        self.lblTotalAPagar.style = style1

        self.lblRestante = zLabelEditPedido(f'Total restante: {utils.currencyFormat(0)}')
        self.lblRestante.style = style1

        self.lblTroco = zLabelEditPedido(f'Troco: {utils.currencyFormat(0)}')
        self.lblTroco.style = style1

        self.impressaoNaoFiscal = ft.Checkbox(
            label="Impressão", 
            value=self.dl.prefs.IMPRESSAO_PEDIDO,
            label_style=ft.TextStyle(size=20, weight=ft.FontWeight.BOLD, color='#2E3349'),
            on_change=lambda e: self.dl.setPrefs()
        )

        self.impressaoFiscal = ft.Checkbox(
            label="Fiscal", 
            value=self.dl.prefs.IMPRESSAO_FISCAL,
            label_style=ft.TextStyle(size=20, weight=ft.FontWeight.BOLD, color='#2E3349'),
            on_change=lambda e: self.dl.setPrefs()
        )

        self.TEF = ft.Checkbox(
            label="TEF", 
            value=self.dl.prefs.TEF,
            label_style=ft.TextStyle(size=20, weight=ft.FontWeight.BOLD, color='#2E3349'),
            on_change=lambda e: self.dl.setPrefs()
        )

        self.comboNumeroImpressora = ft.Dropdown(
            options=[
                ft.dropdown.Option(key='0', text='Impressora 1'),
                ft.dropdown.Option(key='2', text='Impressora 2'),
                ft.dropdown.Option(key='3', text='Impressora 3')
                ],
            value=str(self.dl.prefs.NUMERO_IMPRESSORA),
            bgcolor=ft.colors.WHITE,
            color='#1E293B',
            width=130,
            border_width = 1,
            border_color='#94A3B8',
            on_change=lambda e: self.dl.setPrefs(),
            on_focus=onFocusItem,
            focused_border_color='#2563EB',
            focused_bgcolor=ft.colors.WHITE,
            focused_color='#1E293B'
            )

        printIcon = ft.Icon(
            name=ft.icons.PRINT, 
            color=ft.colors.BLACK
            )
        
        style1 = ft.ButtonStyle(
            text_style=ft.TextStyle(
                size=18
            ),
            bgcolor='#2563EB',
            color=ft.colors.WHITE
        )

        self.btnConcluirPedido = zButton('Concluir / Fechar mesa')
        self.btnConcluirPedido.icon=ft.icons.SAVE
        self.btnConcluirPedido.width=480
        self.btnConcluirPedido.height=40
        self.btnConcluirPedido.style = style1
        self.btnConcluirPedido.on_focus=onFocusItem

        self.btnConcluirPedido.on_click=lambda e: self.concluiPagamentos()
        self.btnConcluirPedido.icon_color = ft.colors.WHITE

        col1 = ft.Column(
            controls=[
                ft.Row([
                    ft.Column(
                        controls=[
                            lblFormaPagto,
                            self.comboPagamento
                            ]
                    ),
                    ft.Column(
                        controls=[
                            lblValorPago,
                            self.txtValorPagoPedido
                            ]
                    ),
                    ft.Column(
                        controls=[
                            lblSave,
                            btnSalvarPagamento
                            ],
                        alignment=ft.VerticalAlignment.END
                    )
                ]),
                ft.Row([
                    ft.Column(
                        controls=[colPagamentos]
                    )
                ]),
                ft.Row([
                    ft.Column(
                        controls=[self.impressaoNaoFiscal]
                    ),
                    ft.Column(
                        controls=[self.impressaoFiscal]
                    ),
                    ft.Column(
                        controls=[self.TEF]
                    ),
                    ft.Column(
                        controls=[printIcon]
                    ),
                    ft.Column(
                        controls=[self.comboNumeroImpressora]
                    )
                ])
            ]
        )

        blankLines = [zLabel('') for i in range(2)]

        col2 = ft.Column(
                controls=[
                    ft.Row([
                        ft.Column(
                            controls=blankLines
                        )]
                    ),
                    ft.Row([
                        ft.Column(
                            controls=[zLabel('')],
                            width=150
                        ),
                        ft.Column(
                            controls=[
                                self.lblTotalProdutos,
                                self.lblAdicional,
                                self.lblDesconto,
                                self.lblTotalAPagar,
                                self.lblRestante,
                                self.lblTroco
                                ],
                            horizontal_alignment=ft.CrossAxisAlignment.END
                        )
                    ]),
                ft.Row([
                    ft.Column(
                        controls=[
                            zLabel('')
                        ]
                    )
                ]),
                ft.Row([
                    ft.Column(
                        controls=[
                            zLabel('')
                        ],
                        width=50
                    ),
                    ft.Column(
                        controls=[
                            self.btnConcluirPedido
                        ]
                    )]
                )
            ])
        
        detail = ft.Row([
            ft.Container(
                content=ft.Column(controls=[col1]),
                bgcolor='#EEF3FA',
                border=ft.border.all(1, '#DBEAFE'),
                border_radius=16,
                padding=12
            ),
            ft.Container(
                content=ft.Column(controls=[col2]),
                bgcolor='#EEF3FA',
                border=ft.border.all(1, '#DBEAFE'),
                border_radius=16,
                padding=12
            )
        ])

        return detail

    def tabEmissaoNFCe(self, onFocusItem: any) -> ft.Row:

        style1 = ft.TextStyle(
            size=22,
            weight=ft.FontWeight.BOLD,
            color=ft.colors.BLACK
        )

        totalPedido = 0.00

        self.lblTotalPedidoNFCe = zLabelEditPedido(f'Total do pedido: {utils.currencyFormat(totalPedido)}')
        self.lblTotalPedidoNFCe.style = style1

        lblCPF = zLabelEditPedido('Incluir CPF na nota?')

        self.txtCPFNFCe = zTextInputCliente('CPF / CNPJ')
        self.txtCPFNFCe.name='txtCPFNFCe'
        self.txtCPFNFCe.on_focus = onFocusItem
        self.txtCPFNFCe.max_length = 15
        self.txtCPFNFCe.width = 325

        style1 = ft.ButtonStyle(
            text_style=ft.TextStyle(
                size=18
            ),
            bgcolor='#2563EB',
            color=ft.colors.WHITE
        )

        btnEmitirNFCe = zDarkButton('Emitir NFC-e')
        btnEmitirNFCe.icon = ft.icons.CHECK
        btnEmitirNFCe.icon_color = ft.colors.WHITE
        btnEmitirNFCe.style = style1
        btnEmitirNFCe.height = 50
        btnEmitirNFCe.on_click=lambda e: self.emiteNFCe()

        btnGerarDoc = zDarkButton('Gerar documento')
        btnGerarDoc.icon = ft.icons.QR_CODE
        btnGerarDoc.icon_color = ft.colors.WHITE
        btnGerarDoc.style = style1
        btnGerarDoc.height = 50
        btnGerarDoc.on_click=lambda e: self.dl.page.run_task(
            self.dl.getCupomFiscal,
            filtroPedido(
                FILTRO=str(self.pedidoSelecionado.NUMERO_PEDIDO),
                ORIGEM='',
                STATUS=[]
            )
        )

        self.timeoutNFCe = 0

        self.lbl_Status_NFCe = zLabelNFCe('')
        
        self.NFCeIcon = ft.Icon(
            name=ft.icons.DONE, 
            color='#023020',
            visible=False
            )

        self.pedidoSelecionado = None

        self.tableItemsNFCe = ft.DataTable(
            border=ft.border.all(1, '#BFDBFE'),
            border_radius=10,
            vertical_lines=ft.BorderSide(1, '#DBEAFE'),
            horizontal_lines=ft.BorderSide(1, '#DBEAFE'),
            column_spacing=5,
            heading_row_color='#DCE9F8',
            heading_row_height=44,
            heading_text_style=ft.TextStyle(
                color='#1E3A5F', weight=ft.FontWeight.BOLD, size=16
            ),
            data_row_color='#F8FAFC',
            data_row_max_height=50,
            data_text_style=ft.TextStyle(color='#1E293B', size=16),
            width=int(self.dl.page.width * .65),
            columns=[
                ft.DataColumn(ft.Text("Produto")),
                ft.DataColumn(ft.Text("Qtde")),
                ft.DataColumn(ft.Text("Preço")),
                ft.DataColumn(ft.Text("Total")),
                ft.DataColumn(ft.Text("Tributo", width=200))
            ],
            rows=[]
        )

        _controls = [
            zLabel(""),
            ft.Container(
                bgcolor='#EEF3FA',
                border=ft.border.all(1, '#DBEAFE'),
                border_radius=12,
                padding=8,
                content=ft.Column(
                    controls=[self.tableItemsNFCe],
                    height=int(self.dl.page.height * .30),
                    scroll=True
                )
            ),
            ft.Container(
                bgcolor='#EEF3FA',
                border=ft.border.all(1, '#DBEAFE'),
                border_radius=16,
                padding=12,
                content=ft.Column(
                controls=[
                    self.lblTotalPedidoNFCe,
                    ft.Row([
                        ft.Column(
                            controls=[lblCPF, self.txtCPFNFCe]
                        ),
                        ft.Column(
                            controls=[zLabel(""), btnEmitirNFCe]
                        ),
                        ft.Column(
                            controls=[zLabel(""), btnGerarDoc]
                        )
                    ]),
                    ft.Row([
                        ft.Column(
                            controls=[self.imgProcessNFCe],
                        ),
                        ft.Column(
                            controls=[self.lbl_Status_NFCe]
                        ),
                        ft.Column(
                            controls=[self.NFCeIcon]
                        )
                    ])
                ],
                alignment=ft.MainAxisAlignment.CENTER
             )
            )
        ]

        col1 = ft.Column(
            controls=_controls,
            alignment=ft.alignment.center
        )

        return ft.Row(
            [col1],
            alignment=ft.MainAxisAlignment.CENTER,
            expand=True
        )

