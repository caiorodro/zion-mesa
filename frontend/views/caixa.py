from datetime import date, datetime, timedelta
from typing import List
import flet as ft

from base.utils import utils
from base.server import zionAPI

from models.aberturaCaixa import aberturaCaixa
from models.dadosFechamento import dadosFechamento
from models.itemCaixa import itemCaixa
from models.fechamentoCaixa import fechamentoCaixa as fCX
from models.filtroCAIXA import filtroCAIXA
from models.filtroFormasPagtoCaixa import filtroFormasPagtoCaixa
from models.filtroListaProduto import filtroListaProduto
from models.formaPagtoCaixa import formaPagtoCaixa
from models.listaDeCaixa import listaDeCaixa
from models.listaDePagamentos import listaDePagamentos
from models.listaDeUsuario import listaDeUsuario
from models.listaFormaPagto import listaFormaPagto
from models.nsu import nsu
from models.totaisPorFormaPagto import totaisPorFormaPagto

from views.fechamentoPrint import fechamentoPrint
from views.SangriaPrint import SangriaPrint

from style.zControls import (
    zLabel, 
    zTextCell, 
    zValueCell, 
    zButton, 
    zIconButton, 
    zValueInput, 
    zLabelEditPedido, 
    zButtonSelectCaixa,
    zLabelPagamento, 
    zValueDiffCell, 
    zInputTextNSUCell, 
    zTextInputPagamento, 
    zLabelTotaisCaixa,
    zButtonConferePagamento
)

class caixa:
    def __init__(self, telaDelivery: any):
        self.dl = telaDelivery

        self.dl.page.run_task(
            self.verificaCaixa
        ).result()

    async def verificaCaixa(self) -> tuple:

        if isinstance(self.dl.ID_CAIXA, int):
            return

        rec = 'PRECISA ABRIR O CAIXA'
        cx = apiCaixa()
        result = await cx.listCaixa()

        if len(result) > 0:
            item1 = result[-1]
            self.dl.ID_CAIXA = item1.ID_ABERTURA
            rec = f'{item1.DATA_ABERTURA}\n{item1.USUARIO}'

            self.dl.btnCaixa.text = rec
            self.dl.btnCaixa.height = 50
            self.dl.btnCaixa.style = ft.ButtonStyle(
                alignment=ft.alignment.center
            )

            self.dl.btnCaixa.update()

        self.dl.btnCaixa.on_click = lambda e: self.dl.page.run_task(
            self.abreJanelaCaixa
        )
        
        return (
            zLabel('Caixa'),
            self.dl.btnCaixa
            )

    def selectItemCaixa(self, record: itemCaixa):
        self.dl.page.close(self.dlgCaixa)
        self.dl.janelaAberta = False

        self.ID_CAIXA = record.ID_ABERTURA
        self.dl.ID_CAIXA = self.ID_CAIXA
        str1 = f'{record.DATA_ABERTURA}\n{record.USUARIO}'

        self.dl.btnCaixa.text = str1
        self.dl.btnCaixa.update()

    def setDataAbertura(self):
        try:
            self.dl.page.close(self.txtDataAbertura)
        except:
            pass

        value = ' '.join([
            datetime.strftime(self.txtDataAbertura.value, "%d/%m/%Y"),
            datetime.strftime(datetime.today(), "%H:%M"),
            ])

        self.btnSelecionarData.text = value
        self.btnSelecionarData.update()

    def okAbertura(self) -> bool:
        try:
            vAbertura = utils.toFloat(self.txtValorAbertura.value)
            return vAbertura > 0.00
        except:
            self.dl.showAlert('Erro ao obter o valor da abertura do caixa')
            return -1

    async def getCaixa(self) -> str:

        try:
            item1 = await apiCaixa().getCaixa(self.ID_CAIXA)

            rec = f'{item1.DATA_ABERTURA}\n{item1.USUARIO}'

            return rec
        except:
            self.dl.showAlert('Não foi possível obter os dados do caixa aberto. Tente reiniciar o sistema, por favor')
            return ''

    async def gravaAberturaCaixa(self):

        valorAbertura = self.txtValorAbertura.value

        if isinstance(valorAbertura, str):
            try:
                valorAbertura = float(self.txtValorAbertura.value.replace(',', '.'))
            except:
                pass

        if valorAbertura < 0.00:
            self.dl.showAlert('Valor de abertura de caixa inválido')
            return

        dados = aberturaCaixa(
            ID_ABERTURA=0,
            DATA_ABERTURA=self.btnSelecionarData.text,
            ID_USUARIO=int(self.comboUsuario.value),
            VALOR_ABERTURA=valorAbertura
        )

        self.ID_CAIXA = await apiCaixa().gravaAberturaCaixa(
            dados
        )

        self.dl.ID_CAIXA = self.ID_CAIXA

        self.focusItemPagamento = ''

        rec = await self.getCaixa()
        self.dl.page.close(self.dlgCaixa)
        self.dl.janelaAberta = False

        self.dl.btnCaixa.text = rec
        self.dl.btnCaixa.update()

    async def abreJanelaCaixa(self):

        def onFocusItem(e):
            self.dl.focusItem = e.control.name

        cx = apiCaixa()
        lista = await cx.listCaixa()

        lblDataAbertura = zLabelEditPedido('Data de abertura')
        lblUsuario = zLabelEditPedido('Usuário')
        lblValor = zLabelEditPedido('Valor de abertura')
        lblSave = zLabelEditPedido('Fé')
        lblSave.color = ft.colors.TRANSPARENT

        self.tableCaixa = ft.DataTable(
            border=ft.border.all(1, '#BFDBFE'),
            border_radius=10,
            vertical_lines=ft.BorderSide(1, '#DBEAFE'),
            horizontal_lines=ft.BorderSide(1, '#DBEAFE'),
            heading_row_color='#B0C4DE',  # Escurecendo a barra de títulos
            heading_row_height=50,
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

            columns=[
                ft.DataColumn(ft.Text("Abertura em", width=130)),
                ft.DataColumn(ft.Text("Usuário", width=130)),
                ft.DataColumn(ft.Text('Valor', width=100)),
                ft.DataColumn(ft.Text('Fechamento em', width=130)),
                ft.DataColumn(ft.Text(''))
            ],
            rows=[]
        )

        self.btnSelecionarData = zButton('Data de abertura')
        self.btnSelecionarData.height = 46

        self.txtDataAbertura = ft.DatePicker(
            value=date.today(),
            first_date=date.today() + timedelta(days=-1),
            last_date=date.today(),
            on_change=lambda e: self.setDataAbertura()
        )

        self.btnSelecionarData.on_click = lambda e: self.page.open(
            self.txtDataAbertura
        )

        self.comboUsuario = ft.Dropdown(
            options=[],
            bgcolor=ft.colors.WHITE,
            color='#1E293B',
            label_style=ft.TextStyle(color='#475569'),
            label='',
            width=280,
            border_width=1,
            border_color='#94A3B8',
            focused_border_color='#2563EB',
            focused_bgcolor=ft.colors.WHITE,
            focused_color='#1E293B'
        )

        listUsuario = cx.listUsuario()

        [self.comboUsuario.options.append(
            ft.dropdown.Option(key=item.ID_USUARIO, text=item.NOME_USUARIO)
            ) for item in listUsuario]

        if len(listUsuario) > 0:
            self.comboUsuario.value = listUsuario[0].ID_USUARIO

        self.txtValorAbertura = zValueInput('')
        self.txtValorAbertura.name='txtValorAbertura'
        self.txtValorAbertura.value = 0
        self.txtValorAbertura.width = 180
        self.txtValorAbertura.on_focus = onFocusItem
        
        btnGravarAbertura = zIconButton()
        btnGravarAbertura.icon = ft.icons.SAVE
        btnGravarAbertura.bgcolor = '#2563EB'
        btnGravarAbertura.height = 46
        btnGravarAbertura.on_click = lambda e: self.dl.page.run_task(
            self.gravaAberturaCaixa
        )

        self.dlgCaixa = ft.AlertDialog(
            bgcolor='#EAF2FD',
            adaptive=True,
            icon=ft.Icon(
                name=ft.icons.MONEY_ROUNDED, 
                color='#1E3A5F'
            ),
            content=ft.Container(
                padding=12,
                border=ft.border.all(1, '#BFDBFE'),
                border_radius=16,
                bgcolor='#E6EEF8',
                content=ft.Column(
                    controls=[
                        ft.Row(
                            [
                                ft.Column([lblDataAbertura, self.btnSelecionarData]),
                                ft.Column([lblUsuario, self.comboUsuario]),
                                ft.Column([lblValor, self.txtValorAbertura]),
                                ft.Column([lblSave, btnGravarAbertura])
                            ]
                        ),
                        ft.Row(
                            [ft.Column([self.tableCaixa])]
                        )
                    ],
                    scroll=True
                )
            ),
            on_dismiss=lambda e: self.dl.dismissJanela()
        )

        self.dl.page.open(self.dlgCaixa)
        self.dl.janelaAberta = True

        self.setDataAbertura()

        self.tableCaixa.rows = [
            ft.DataRow(cells=[
                zTextCell(record.DATA_ABERTURA, 120, bold=True),
                zTextCell(record.USUARIO, 120, bold=True),
                zValueCell(utils.currencyFormat(record.VALOR_ABERTURA), bold=True),
                zTextCell(record.DATA_FECHAMENTO),
                zButtonSelectCaixa(
                    itemCaixa(
                        ID_ABERTURA=record.ID_ABERTURA, 
                        DATA_ABERTURA=record.DATA_ABERTURA, 
                        USUARIO=record.USUARIO, 
                        VALOR_ABERTURA=record.VALOR_ABERTURA,
                        DATA_FECHAMENTO=record.DATA_FECHAMENTO
                        ), 
                        self.selectItemCaixa
                    )
            ])
            
            for record in lista]

        self.tableCaixa.update()

class fechamentoCaixa:

    def __init__(self, telaDelivery: any):
        self.dl = telaDelivery

        self.itemCaixa = None
        self.api = zionAPI()
        self.initControls()

    async def busca_Formas_de_Pagto_no_Caixa(self) -> List[formaPagtoCaixa]:

        if not isinstance( self.dl.ID_CAIXA, int):
            return []

        fp = self.comboPagamento_Fechamento.value

        if fp is None:
            fp = 'DINHEIRO'

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}busca_Formas_de_Pagto_no_Caixa',
            filtroFormasPagtoCaixa(
                ID_CAIXA=self.dl.ID_CAIXA,
                FORMA_PAGTO=fp,
                NUMERO_IMPRESSORA=self.dl.prefs.NUMERO_IMPRESSORA
            ).__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            list1 = result.json()

            listResult = [formaPagtoCaixa(**item) for item in list1]

            self.comboPagamento_Fechamento.options = [
                ft.dropdown.Option(
                        key=f'{item.DESCRICAO_FORMA}',
                        text=f'{item.DESCRICAO_FORMA}'
                        )
                for item in listResult
            ]

            recDinheiro = list(
                filter(lambda e: 'dinheiro' in e.DESCRICAO_FORMA.lower(), listResult)
            )

            if len(recDinheiro) > 0:
                self.comboPagamento_Fechamento.value = f'{recDinheiro[0].DESCRICAO_FORMA}'

            elif len(recDinheiro) == 0 and len(listResult) > 0:
                self.comboPagamento_Fechamento.value = f'{listResult[0].DESCRICAO_FORMA}'

            self.comboPagamento_Fechamento.update()

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    def get_Totais_Por_Forma_Pagto(self) -> totaisPorFormaPagto:
        if not isinstance( self.dl.ID_CAIXA, int):
            return []

        fp = self.comboPagamento_Fechamento.value

        if fp is None:
            fp = 'DINHEIRO'

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}get_Totais_Por_Forma_Pagto',
            filtroFormasPagtoCaixa(
                ID_CAIXA=self.dl.ID_CAIXA,
                FORMA_PAGTO=fp,
                NUMERO_IMPRESSORA=self.dl.prefs.NUMERO_IMPRESSORA
            ).__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result.json()

            listResult = totaisPorFormaPagto(**message)

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult
    
    def setTotais(self, totais: totaisPorFormaPagto, fechamento: List[dadosFechamento]):

        if isinstance(totais, list):
            return
        
        subTotal = totais.TOTAL_PAGTO 

        self.dlAbertura.value = utils.currencyFormat(0.00)

        self.dlTotalVendas.value = utils.currencyFormat(subTotal)
        self.dlDesconto.value = utils.currencyFormat(totais.DESCONTO)
        self.dlSangrias.value = utils.currencyFormat(totais.SANGRIA)
        self.dlReforcos.value = utils.currencyFormat(totais.REFORCO)

        if totais.FORMA_PAGTO.upper() == 'DINHEIRO':
            self.dlAbertura.value = utils.currencyFormat(self.itemCaixa.VALOR_ABERTURA)
            totais.TOTAL_FINAL += self.itemCaixa.VALOR_ABERTURA

        self.dlTotalFinal.value = utils.currencyFormat(totais.TOTAL_FINAL)

        self.calculaDiferenca()

        self.lblDadosFechamento.value = ''
        self.lblDadosFechamento.update()

        for record in fechamento:
            self.setFechamento(record)
            break

        [item.update() for item in 
            (self.dlAbertura,
            self.dlTotalVendas,
            self.dlDesconto,
            self.dlSangrias,
            self.dlReforcos,
            self.dlTotalFinal)]

    def calculaDiferenca(self):
        value = 0.00

        try:
            value = utils.toNumber(self.txtValorFechamento.value)
        except:
            pass

        self.diferenca = round(
            value - utils.toNumber(self.dlTotalFinal.value),
            2
        )

    def dismissJanela(self):
        self.dl.janelaAberta = False
        self.dl.focusItemPagamento = ''

    async def getTotalVenda(self):

        self.btnConcluir_Fechamento.visible = False
        self.btnConcluir_Fechamento.update()

        pagamentos = self.listaPagamentosPorForma()

        totais = self.get_Totais_Por_Forma_Pagto()
        fechamento = self.get_Totais_Fechamento()

        self.setTotais(totais, fechamento)

        self.tablePagamentos.rows = []
        self.tablePagamentos.update()

        self.tablePagamentos.rows = [
            ft.DataRow(cells=[
                zTextCell(record.NUMERO_PEDIDO, bold=True),
                zTextCell(record.DATA_HORA, bold=True),
                zTextCell(record.STATUS_PEDIDO, bold=True),
                zTextCell(record.CLIENTE, bold=True),
                zValueCell(utils.currencyFormat(record.TOTAL_PEDIDO), bold=True),
                self.diferencaTotalPedido(
                    record.TOTAL_PEDIDO, 
                    record.TOTAL_PAGO
                    ),
                zInputTextNSUCell(
                    nsu(
                        ID_PAGAMENTO=record.ID_PAGAMENTO,
                        NSU=record.CODIGO_NSU
                    ),
                    self.gravaNSU
                ),
                zButtonConferePagamento(
                    record,
                    self.conferePagamento
                )
            ])

            for record in pagamentos
        ]

        self.tablePagamentos.update()
        self.somaPagamentos()
        self.txtValorFechamento.focus()

    def get_Totais_Fechamento(self) -> List[dadosFechamento]:
        fp = self.comboPagamento_Fechamento.value

        if fp is None:
            fp = 'DINHEIRO'

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}get_Totais_Fechamento',
            filtroFormasPagtoCaixa(
                ID_CAIXA=self.dl.ID_CAIXA,
                FORMA_PAGTO=fp,
                NUMERO_IMPRESSORA=self.dl.prefs.NUMERO_IMPRESSORA
            ).__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result.json()

            listResult = [dadosFechamento(**item) for item in message]

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    def somaPagamentos(self):
        soma = 0.00

        if len(self.tablePagamentos.rows) > 0:
            soma = sum([
                utils.toNumber(item.cells[5].content.content.value)
                  for item in self.tablePagamentos.rows
            ])

        self.lblSoma.value = f'Soma: {utils.currencyFormat(soma)}'
        self.lblSoma.update()

    def gravaNSU(self, pgNsu: nsu):
        result = self.api.makeRequest(
            'post',
            f'{self.api.url}gravaNSU',
            pgNsu.__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        if result.status_code == 200:
            self.txtValorFechamento.focus()

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )    

    async def gravaFechamentoCaixa(self):

        fp = self.comboPagamento_Fechamento.value

        if fp is None:
            self.dl.showAlert('Forma de pagamento inválida')
            return
        
        cx = apiCaixa()

        filtro = filtroCAIXA(
            ID_CAIXA = self.dl.ID_CAIXA
        )
        
        if not await cx.verificaCaixaAberto(filtro):
            self.dl.showAlert('Esse caixa já consta como fechado')
            return False

        d = datetime.strftime(datetime.now(), '%d/%m/%Y %H:%M')
        value = 0.00

        try:
            value = utils.toNumber(self.txtValorFechamento.value)
        except:
            self.dl.showAlert('Erro ao obter o valor do fechamento')
            return

        if value <= 0.00:
            self.dl.showAlert('Informe um valor maior que zero para registrar o fechamento')
            return
        
        self.calculaDiferenca()

        dados = fCX(
            ID_ABERTURA=self.dl.ID_CAIXA,
            FORMA_PAGTO=fp,
            VALOR_FECHAMENTO=value,
            DATA_FECHAMENTO=d,
            DIFERENCA=self.diferenca,
            ID_FECHAMENTO_LOCAL=0,
            ID_TERMINAL=0
        )

        result = self.api.makeRequest(
            'post',
            f'{self.api.url}gravaFechamentoCaixa',
            dados.__dict__
        )

        if result is None:
            self.dl.showAlert(f'Erro interno. Verifique se o servidor {self.api.url} está funcionando')

        if result.status_code == 200:
            message = result.json()

            self.lblDadosFechamento.value = ''
            self.lblDadosFechamento.update()

            self.setFechamento(
                dadosFechamento(**message)
            )

            self.txtValorFechamento.value = ''
            self.txtValorFechamento.update()

        elif result.status_code not in [200]:
            self.dl.showAlert(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

    def setFechamento(self, record: dadosFechamento):
        self.lblDadosFechamento.value = '\n'.join((
            'Dados de fechamento',
            f'{record.DATA_FECHAMENTO}',
            f'Valor: {utils.currencyFormat(record.VALOR_FECHAMENTO)}',
            f'Diferença: {utils.currencyFormat(record.DIFERENCA)}'
        ))

        self.btnConcluir_Fechamento.visible = True

        [item.update() for item in (self.lblDadosFechamento, self.btnConcluir_Fechamento)]

    async def concluiResumoFechamento(self, impressora: str):
        # Antes o fechamento era impresso pelo servidor (setImpressaoCaixa
        # marcava tb_abertura_caixa.IMPRESSAO). Agora, igual ao Zion PDV, o
        # próprio terminal imprime o resumo e as sangrias na impressora
        # escolhida no combo da janela.
        if not isinstance(self.dl.ID_CAIXA, int):
            self.dl.showAlert('Nenhum caixa aberto para concluir o fechamento')
            return

        if not impressora:
            self.dl.showAlert('Selecione a impressora para imprimir o fechamento')
            return

        idCaixaFechado = self.dl.ID_CAIXA

        self.dl.page.close(self.dlgFechamento)

        self.dl.ID_CAIXA = None
        self.dl.btnCaixa.text = 'PRECISA ABRIR O CAIXA'
        self.dl.btnCaixa.update()

        self.dl.showWarning(
            'Aguarde a impressão do fechamento',
            2
        )

        # O fechamento já foi gravado (gravaFechamentoCaixa) -- falha na
        # impressão (impressora desligada, driver, servidor) não pode
        # impedir a conclusão, só avisa o operador.
        try:
            await self.imprimeFechamento(idCaixaFechado, impressora)
        except Exception as ex:
            print(f'[concluiResumoFechamento] Falha ao imprimir (fechamento já foi registrado): {ex}')
            self.dl.showAlert(
                'Fechamento registrado, mas não foi possível imprimir o resumo agora.'
            )

    async def imprimeFechamento(self, idCaixa: int, impressora: str):
        fe = fechamentoPrint(
            idCaixa,
            impressora
        )

        await fe.printFechamento()

        sa = SangriaPrint(
            filtroCAIXA(
                ID_CAIXA=idCaixa
            ),
            impressora
        )

        await sa.printSangria()

    async def reimprimeFechamento(self, impressora: str):
        if not isinstance(self.dl.ID_CAIXA, int):
            self.dl.showAlert('Nenhum caixa aberto para imprimir')
            return

        if not impressora:
            self.dl.showAlert('Selecione a impressora para imprimir o fechamento')
            return

        try:
            await self.imprimeFechamento(self.dl.ID_CAIXA, impressora)
        except Exception as ex:
            print(f'[reimprimeFechamento] Falha ao imprimir: {ex}')
            self.dl.showAlert(
                f'Não foi possível imprimir o fechamento.\n{ex}'
            )

    def listaPagamentosPorForma(self) -> List[listaDePagamentos]:
        if not isinstance( self.dl.ID_CAIXA, int):
            return []

        fp = self.comboPagamento_Fechamento.value

        if fp is None:
            fp = 'DINHEIRO'

        result = self.api.makeRequest(
            'get',
            f'{self.api.url}listaPagamentosPorForma',
            filtroFormasPagtoCaixa(
                ID_CAIXA=self.dl.ID_CAIXA,
                FORMA_PAGTO=fp,
                NUMERO_IMPRESSORA=self.dl.prefs.NUMERO_IMPRESSORA
            ).__dict__
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result.json()

            listResult = [listaDePagamentos(**item) for item in message]

        elif result.status_code not in [200]:
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    def diferencaTotalPedido(self, total: float, pago: float):
        retorno = zValueCell(utils.currencyFormat(pago))

        if pago < total:
            retorno = zValueDiffCell(utils.currencyFormat(pago))

        return retorno
    
    def atualizaGridPagamentos(self):
        pagamentos = self.listaPagamentosPorForma()

        self.tablePagamentos.rows = [
            ft.DataRow(
                cells=[
                    zTextCell(record.NUMERO_PEDIDO, bold=True),
                    zTextCell(record.DATA_HORA, bold=True),
                    zTextCell(record.STATUS_PEDIDO, bold=True),
                    zTextCell(record.CLIENTE, bold=True),
                    zValueCell(utils.currencyFormat(record.TOTAL_PEDIDO), bold=True),
                    self.diferencaTotalPedido(record.TOTAL_PEDIDO, record.TOTAL_PAGO),
                    zInputTextNSUCell(
                        nsu(ID_PAGAMENTO=record.ID_PAGAMENTO, NSU=record.CODIGO_NSU),
                        self.gravaNSU,
                    ),
                    zButtonConferePagamento(
                        record,
                        self.conferePagamento
                    )
                ]
            )
            for record in pagamentos
        ]

        self.tablePagamentos.update()

    async def conferePagamento(self, item: listaDePagamentos):

        result = self.api.makeRequest(
            "post", 
            f"{self.api.url}conferePagamento", 
            item.__dict__
        )

        if result is None:
            raise Exception(
                f"Erro interno. Verifique se o servidor {self.url} está funcionando"
            )

        if result.status_code == 200:
            self.atualizaGridPagamentos()

        elif result.status_code not in [200]:
            raise Exception(
                f"Erro interno. Entre em contato com o suporte da Zion\n{result.text}"
            )

    def initControls(self):

        def onFocusItem(e):

            if isinstance(e.control, ft.Dropdown):
                self.focusItemPagamento = 'comboPagamento_Fechamento'
                return

            self.dl.focusItemPagamento = e.control.name

        x = ''

        if self.itemCaixa is not None:
            x = '<br>'.join((
                f'Caixa atual: {self.itemCaixa.DATA_ABERTURA}',
                f'Usuário: {self.itemCaixa.USUARIO}'
            ))

        self.lblCaixaAtual = zLabelPagamento(x)
        self.lblCaixaAtual.size = 18

        lblFormaPagto = zLabelPagamento('Forma de pagamento')

        self.comboPagamento_Fechamento = ft.Dropdown(
            options=[],
            bgcolor=ft.colors.WHITE,
            color='#1E293B',
            width=220,
            border_width=1,
            border_color='#94A3B8',
            on_change=lambda e: self.dl.page.run_task(
                self.getTotalVenda
            ),
            on_focus=onFocusItem,
            focused_border_color='#2563EB',
            focused_bgcolor=ft.colors.WHITE,
            focused_color='#1E293B'
        )

        lblValorFechamento = zLabelPagamento('Valor de fechamento')
        self.txtValorFechamento = zTextInputPagamento('')
        self.txtValorFechamento.width = 180
        self.txtValorFechamento.on_focus = onFocusItem
        self.txtValorFechamento.name = 'txtValorFechamento'

        lblAbertura = zLabelTotaisCaixa('Abertura')
        lblTotalVendas = zLabelTotaisCaixa('+Vendas')
        lblDesconto = zLabelTotaisCaixa('Desconto')
        lblSangrias = zLabelTotaisCaixa('-Sangrias')
        lblReforcos = zLabelTotaisCaixa('+Reforços')
        lblTotalFinal = zLabelTotaisCaixa('=Total final')

        self.dlAbertura = zLabelTotaisCaixa('R$0,00')
        self.dlTotalVendas = zLabelTotaisCaixa('R$0,00')
        self.dlDesconto = zLabelTotaisCaixa('R$0,00')
        self.dlSangrias = zLabelTotaisCaixa('R$0,00')
        self.dlSangrias.color = ft.colors.RED
        self.dlReforcos = zLabelTotaisCaixa('R$0,00')
        self.dlTotalFinal = zLabelTotaisCaixa('R$0,00')

        self.btnSalvar_Fechamento = zIconButton()
        self.btnSalvar_Fechamento.icon = ft.icons.SAVE
        self.btnSalvar_Fechamento.on_click = lambda e: self.dl.page.run_task(
            self.gravaFechamentoCaixa
        )

        self.btnSalvar_Fechamento.name='btnSalvar_Fechamento'
        self.btnSalvar_Fechamento.on_focus = onFocusItem

        self.lblDadosFechamento = zLabelPagamento('')
        self.lblDadosFechamento.size = 18

        self.tablePagamentos  = ft.DataTable(
            border=ft.border.all(1, '#BFDBFE'),
            border_radius=10,
            vertical_lines=ft.BorderSide(1, '#DBEAFE'),
            horizontal_lines=ft.BorderSide(1, '#DBEAFE'),
            heading_row_color='#B0C4DE',  # Escurecendo a barra de títulos
            heading_row_height=50,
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
            width=1020,

            columns=[
                ft.DataColumn(ft.Text("Nr.Pedido")),
                ft.DataColumn(ft.Text("Data e hora")),
                ft.DataColumn(ft.Text("Status")),
                ft.DataColumn(ft.Text("Cliente")),
                ft.DataColumn(ft.Text("Total pedido")),
                ft.DataColumn(ft.Text("Total pago")),
                ft.DataColumn(ft.Text("NSU")),
                ft.DataColumn(ft.Text(""))
            ],
            rows=[]
        )

        _height = int(self.dl.page.height * .34)

        colLista2 = ft.Column(
            controls=[self.tablePagamentos],
            scroll=ft.ScrollMode.ALWAYS,
            height=_height
        )

        self.btnConcluir_Fechamento = zButton('Concluir')
        self.btnConcluir_Fechamento.style = ft.ButtonStyle(
            text_style=ft.TextStyle(
                size=18
            )
        )

        self.btnConcluir_Fechamento.height = 40

        impressoras = utils.getPrinters()

        self.comboImpressora_Fechamento = ft.Dropdown(
            bgcolor=ft.colors.WHITE,
            color='#1E293B',
            width=250,
            border_width=1,
            border_color='#94A3B8',
            focused_border_color='#2563EB',
            focused_bgcolor=ft.colors.WHITE,
            focused_color='#1E293B',
            value=utils.getDefaultPrinter(),
            options=[
                ft.dropdown.Option(
                    key=f'{item}', text=f'{item}'
                )
                for item in impressoras
            ]
        )

        self.btnImprimir_Fechamento = zIconButton()
        self.btnImprimir_Fechamento.icon = ft.icons.PRINT
        self.btnImprimir_Fechamento.tooltip = 'Imprimir o resumo do fechamento'
        self.btnImprimir_Fechamento.on_click = lambda e: self.dl.page.run_task(
            self.reimprimeFechamento,
            self.comboImpressora_Fechamento.value
        )
        self.btnImprimir_Fechamento.name = 'btnImprimir_Fechamento'
        self.btnImprimir_Fechamento.on_focus = onFocusItem

        self.btnConcluir_Fechamento.on_click = lambda e: self.dl.page.run_task(
            self.concluiResumoFechamento,
            self.comboImpressora_Fechamento.value
        )
        self.btnConcluir_Fechamento.name='btnConcluir_Fechamento'
        self.btnConcluir_Fechamento.on_focus = onFocusItem
        self.btnConcluir_Fechamento.visible = False

        self.lblSoma = zLabelPagamento('')
        self.lblSoma.style = ft.TextStyle(
            size=26,
            weight=ft.FontWeight.BOLD,
            color='#0F172A'
        )

        contentSoma = ft.Column(
            controls=[
                ft.Row([
                    ft.Column(
                        controls=[self.comboImpressora_Fechamento],
                        height=40
                    ),
                    ft.Column(
                        controls=[self.btnImprimir_Fechamento],
                        height=40
                    ),
                    ft.Column(
                        controls=[zLabel('')],
                        width=430,
                        height=40
                    ),
                    ft.Column(
                        controls=[self.lblSoma]
                    ),
                    ft.Column(
                        controls=[self.btnConcluir_Fechamento]
                    )
                ])
            ]
        )

        content1 = ft.Column(
            controls=[
                ft.Row([
                    ft.Column(
                        controls=[
                            self.lblCaixaAtual
                        ],
                        width=250
                    ),
                    ft.Column(
                        controls=[
                            lblFormaPagto,
                            self.comboPagamento_Fechamento
                        ],
                        width=250
                    ),
                    ft.Column(
                        controls=[
                            lblValorFechamento,
                            self.txtValorFechamento
                        ]
                    ),
                    ft.Column(
                        controls=[
                            zLabel(''),
                            self.btnSalvar_Fechamento
                        ]
                    ),
                    ft.Column(
                        controls=[
                            zLabel(''),
                            zLabel(''),
                        ]
                    ),
                    ft.Column(
                        controls=[
                            self.lblDadosFechamento
                        ],
                        width=250
                    )
                ]),
                ft.Row([]),
                ft.Row([
                    ft.Column(
                        controls=[lblAbertura, self.dlAbertura],
                        width=150
                    ),
                    ft.Column(
                        controls=[lblTotalVendas, self.dlTotalVendas],
                        width=150
                    ),
                    ft.Column(
                        controls=[lblDesconto, self.dlDesconto],
                        width=150
                    ),
                    ft.Column(
                        controls=[lblSangrias, self.dlSangrias],
                        width=150
                    ),
                    ft.Column(
                        controls=[lblReforcos, self.dlReforcos],
                        width=150
                    ),
                    ft.Column(
                        controls=[lblTotalFinal, self.dlTotalFinal],
                        width=150
                    )
                ]),
                ft.Row([]),
                ft.Row([
                    ft.Column(
                        controls=[colLista2]
                    )
                ]),
                contentSoma
            ]
        )

        self.dlgFechamento = ft.AlertDialog(
            bgcolor='#EAF2FD',
            adaptive=True,
            icon=ft.Icon(
                name=ft.icons.MONEY_OFF_CSRED_ROUNDED, 
                color='#1E3A5F'
            ),
            content=ft.Container(
                padding=12,
                border=ft.border.all(1, '#BFDBFE'),
                border_radius=16,
                bgcolor='#E6EEF8',
                content=ft.Column(
                    controls=[
                        content1
                    ],
                    scroll=True
                )
            ),
            on_dismiss=lambda e: self.dismissJanela()
        )

        self.diferenca = 0.00

class apiCaixa:
    def __init__(self):
        self.util = zionAPI()
        self.url = self.util.url

    def listFormaPagto(self, filtro: filtroListaProduto) -> List[listaFormaPagto]:
        result = self.util.makeRequest(
            'get',
            f'{self.url}listFormaPagto',
            filtro.__dict__
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        listResult = []

        if result.status_code == 200:

            list1 = result.json()

            listResult = [listaFormaPagto(**item) for item in list1]

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return listResult

    async def listCaixa(self):
        result = self.util.makeRequest(
            'get',
            f'{self.url}listCaixa',
            None
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        listResult = []

        if result.status_code == 200:

            list1 = result.json()

            listResult = [listaDeCaixa(**item) for item in list1]

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return listResult
    
    async def gravaAberturaCaixa(self, dados: aberturaCaixa) -> int:
        result = self.util.makeRequest(
            'post',
            f'{self.url}gravaAberturaCaixa',
            dados.__dict__
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        retorno = -1

        if result.status_code == 200:
            retorno = int(result.text)

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return retorno
    
    async def getCaixa(self, ID_CAIXA: int) -> listaDeCaixa:
        result = self.util.makeRequest(
            'get',
            f'{self.url}getCaixa',
            filtroCAIXA(
                ID_CAIXA = ID_CAIXA
            ).__dict__
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        retorno = -1

        if result.status_code == 200:
            rec = result.json()

            retorno = listaDeCaixa(**rec)

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return retorno
    
    def listUsuario(self):
        result = self.util.makeRequest(
            'get',
            f'{self.url}listUsuario',
            None
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        listResult = []

        if result.status_code == 200:

            list1 = result.json()

            listResult = [listaDeUsuario(**item) for item in list1]

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return listResult
    
    def saveOrder(self, order: dict) -> bool:
        result = self.util.makeRequest(
            'post',
            f'{self.url}saveOrder',
            order
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        if result.status_code == 200:
           return True 

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')


    async def verificaCaixaAberto(self, filtro: filtroCAIXA) -> bool:
        result = self.util.makeRequest(
            'get',
            f'{self.url}verificaCaixaAberto',
            filtro.__dict__
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        retorno = False

        if result.status_code == 200:
            rec = result.text

            retorno = rec == 'true'

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return retorno
