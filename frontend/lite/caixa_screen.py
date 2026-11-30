"""Caixa da interface lite: abrir/usar um caixa e fechar o caixa.

Mesmo fluxo e mesmas rotas de views/caixa.py (caixa + fechamentoCaixa):
- abrir caixa (data de hoje ou de ontem, usuário, valor) ou passar a usar
  um caixa que já está aberto;
- fechamento forma a forma: escolhe a forma, confere os totais
  (abertura, vendas, desconto, sangrias, reforços), registra o valor
  contado, confere os pagamentos (NSU / conferir) e conclui -- o resumo
  e as sangrias saem na impressora escolhida.
"""

import asyncio
from datetime import date, datetime, timedelta

import flet as ft

from lite import theme
from lite.widgets import (
    primary_button, ghost_button, icon_button, text_field, money_field,
    dropdown, snack, linha_valor, loading_ring,
)

from base.utils import utils
from models.filtroCAIXA import filtroCAIXA


class CaixaWidget:
    def __init__(self, page: ft.Page, api, get_prefs, ao_mudar=None, app=None):
        self.page = page
        self.api = api
        self.get_prefs = get_prefs
        self.ao_mudar = ao_mudar
        self.app = app

        self.id_caixa = None
        self.info_caixa = None

        self._icone = ft.Icon(ft.icons.POINT_OF_SALE, size=16, color=theme.INK_DIM)
        self._texto = theme.body('Verificando caixa...', size=12, color=theme.INK_DIM)

        self.botao = ft.Container(
            content=ft.Row(controls=[self._icone, self._texto], spacing=6, tight=True),
            bgcolor=theme.SURFACE_RAISED,
            padding=ft.padding.symmetric(horizontal=12, vertical=9),
            border_radius=theme.RADIUS_SM,
            border=ft.border.all(1, theme.BORDER),
            on_click=lambda e: self.abre_caixa(),
            tooltip='Abrir caixa ou trocar o caixa em uso',
            ink=True,
        )

        self.botao_sangria = ghost_button('Sangria', icon=ft.icons.OUTBOX_OUTLINED,
                                          on_click=lambda e: self.abre_sangria())
        self.botao_reforco = ghost_button('Reforço', icon=ft.icons.MOVE_TO_INBOX_OUTLINED,
                                          on_click=lambda e: self.abre_reforco())
        self.botao_fechar = ghost_button('Fechar caixa', icon=ft.icons.LOCK_CLOCK_OUTLINED,
                                         on_click=lambda e: self.abre_fechamento())

    # -- estado --------------------------------------------------------

    @property
    def aberto(self) -> bool:
        return isinstance(self.id_caixa, int) and self.id_caixa > 0

    def verificar(self):
        """Mesmo critério de caixa.verificaCaixa: o último caixa da lista
        de abertos é o caixa em uso."""
        try:
            caixas = self.api.listCaixa()
        except Exception as ex:
            self._mostra('Caixa indisponível', theme.DANGER)
            snack(self.page, f'Não foi possível verificar o caixa: {ex}', erro=True)
            return

        if caixas:
            self._usa(caixas[-1])
        else:
            self._sem_caixa()

    def _usa(self, item):
        self.id_caixa = item.ID_ABERTURA
        self.info_caixa = item
        self._mostra(f'{item.USUARIO} · {item.DATA_ABERTURA}', theme.OK)

    def _sem_caixa(self):
        self.id_caixa = None
        self.info_caixa = None
        self._mostra('Abrir caixa', theme.SIGNAL)

    def _mostra(self, texto, cor):
        self._icone.color = cor
        self._texto.value = texto
        self._texto.color = cor
        for b in (self.botao_sangria, self.botao_reforco, self.botao_fechar):
            b.visible = self.aberto

        try:
            self.botao.update()
            self.botao_sangria.update()
            self.botao_reforco.update()
            self.botao_fechar.update()
        except Exception:
            pass

    def exige_aberto(self) -> bool:
        if not self.aberto:
            snack(self.page, 'Abra o caixa antes de atender as mesas', erro=True)
            return False
        return True

    # -- abrir / escolher caixa -----------------------------------------

    def abre_caixa(self):
        try:
            usuarios = self.api.listUsuario()
            caixas = self.api.listCaixa()
        except Exception as ex:
            snack(self.page, f'Não foi possível carregar o caixa: {ex}', erro=True)
            return

        hoje = date.today()
        estado = {'data': hoje}

        btn_data = ghost_button(hoje.strftime('%d/%m/%Y'), icon=ft.icons.EVENT)

        picker = ft.DatePicker(
            value=datetime.combine(hoje, datetime.min.time()),
            first_date=datetime.combine(hoje - timedelta(days=1), datetime.min.time()),
            last_date=datetime.combine(hoje, datetime.min.time()),
        )

        def _muda_data(e):
            if picker.value:
                estado['data'] = picker.value.date() if isinstance(picker.value, datetime) else picker.value
                btn_data.text = estado['data'].strftime('%d/%m/%Y')
                btn_data.update()

        picker.on_change = _muda_data
        btn_data.on_click = lambda e: self.page.open(picker)

        combo_usuario = dropdown(
            'Usuário',
            options=[ft.dropdown.Option(key=str(u.ID_USUARIO), text=u.NOME_USUARIO) for u in usuarios],
            value=str(usuarios[0].ID_USUARIO) if usuarios else None,
            width=220,
        )

        txt_valor = money_field('Valor de abertura', value=0, width=160)

        def _abrir(e=None):
            if not combo_usuario.value:
                snack(self.page, 'Selecione o usuário', erro=True)
                return

            try:
                valor = utils.toFloat(txt_valor.value or 0)
            except Exception:
                snack(self.page, 'Valor de abertura inválido', erro=True)
                return

            if valor < 0:
                snack(self.page, 'Valor de abertura inválido', erro=True)
                return

            data_abertura = ' '.join((
                estado['data'].strftime('%d/%m/%Y'),
                datetime.now().strftime('%H:%M'),
            ))

            try:
                id_caixa = self.api.gravaAberturaCaixa(int(combo_usuario.value), valor, data_abertura)
                self._usa(self.api.getCaixa(id_caixa))
            except Exception as ex:
                snack(self.page, f'Não foi possível abrir o caixa: {ex}', erro=True)
                return

            self.page.close(dlg)
            snack(self.page, 'Caixa aberto')

            if self.ao_mudar:
                self.ao_mudar()

        txt_valor.on_submit = _abrir

        def _usar(item):
            self._usa(item)
            self.page.close(dlg)
            snack(self.page, f'Usando o caixa de {item.USUARIO} ({item.DATA_ABERTURA})')

            if self.ao_mudar:
                self.ao_mudar()

        def _linha_caixa(item):
            em_uso = self.id_caixa == item.ID_ABERTURA

            return ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                theme.body(item.USUARIO, size=13, weight=ft.FontWeight.W_600),
                                theme.body(f'Aberto em {item.DATA_ABERTURA} · {utils.currencyFormat(item.VALOR_ABERTURA)}',
                                           size=12, color=theme.INK_DIM),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                        theme.body('Em uso', size=12, color=theme.OK, weight=ft.FontWeight.W_600) if em_uso
                        else ghost_button('Usar este caixa', on_click=lambda e, it=item: _usar(it)),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=ft.padding.symmetric(horizontal=12, vertical=8),
                bgcolor=theme.SURFACE,
                border_radius=theme.RADIUS_SM,
                border=ft.border.all(1, theme.OK if em_uso else theme.BORDER),
            )

        lista_caixas = [_linha_caixa(c) for c in caixas] or [
            theme.body('Nenhum caixa aberto. Abra um caixa para começar a atender.', size=12, color=theme.INK_DIM)
        ]

        dlg = ft.AlertDialog(
            bgcolor=theme.SURFACE_RAISED,
            title=theme.display('Caixa', size=18),
            content=ft.Container(
                width=560,
                content=ft.Column(
                    controls=[
                        theme.label('Abrir um caixa novo'),
                        ft.Row(controls=[btn_data, combo_usuario, txt_valor], spacing=theme.SPACE_SM, wrap=True),
                        primary_button('Abrir caixa', icon=ft.icons.LOCK_OPEN, on_click=_abrir),
                        ft.Divider(color=theme.BORDER, height=theme.SPACE_LG),
                        theme.label('Caixas abertos'),
                        *lista_caixas,
                    ],
                    spacing=theme.SPACE_SM,
                    tight=True,
                    scroll=ft.ScrollMode.AUTO,
                ),
            ),
            actions=[ft.TextButton('Fechar', on_click=lambda e: self.page.close(dlg),
                                   style=ft.ButtonStyle(color=theme.INK_DIM))],
        )

        self.page.open(dlg)
        txt_valor.focus()

    # -- sangria / reforço -----------------------------------------------

    def abre_sangria(self):
        if not self.exige_aberto():
            return

        self._abre_lancamento(
            titulo='Sangria',
            explicacao='Dinheiro que sai do caixa (pagamento de fornecedor, vale, depósito...). '
                       'Só é registrada se houver dinheiro suficiente no caixa.',
            cor_valor=theme.DANGER,
            listar=lambda: [
                (i['DATA_SANGRIA'], i['DESCRICAO_SANGRIA'], i['USUARIO'], i['VALOR_SANGRIA'])
                for i in self.api.listaSangria(self.id_caixa, self.info_caixa.DATA_ABERTURA)
            ],
            gravar=lambda descricao, valor: self.api.gravaSangria(self.id_caixa, descricao, valor),
        )

    def abre_reforco(self):
        if not self.exige_aberto():
            return

        self._abre_lancamento(
            titulo='Reforço',
            explicacao='Dinheiro que entra no caixa sem ser venda (troco, moedas...).',
            cor_valor=theme.OK,
            listar=lambda: [
                (i['DATA_REFORCO'], i['DESCRICAO_REFORCO'], i['USUARIO'], i['VALOR_REFORCO'])
                for i in self.api.listaReforco(self.id_caixa, self.info_caixa.DATA_ABERTURA)
            ],
            gravar=lambda descricao, valor: self.api.gravaReforco(self.id_caixa, descricao, valor),
        )

    def _abre_lancamento(self, titulo, explicacao, cor_valor, listar, gravar):
        """Diálogo único de sangria/reforço: lançamentos do caixa em uso +
        registrar um novo (descrição e valor). Mesmo fluxo do Delivery lite."""
        lista = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, height=220)
        total = theme.display('R$ 0,00', size=16, color=cor_valor)

        txt_descricao = text_field('Descrição', expand=True, max_length=120,
                                   hint_text='Ex.: pagamento do gelo')
        txt_valor = money_field('Valor', value='', width=150)
        btn_registrar = primary_button(f'Registrar {titulo.lower()}', icon=ft.icons.SAVE)

        def _redesenha():
            try:
                itens = listar()
            except Exception as ex:
                snack(self.page, f'Não foi possível carregar os lançamentos: {ex}', erro=True)
                itens = []

            lista.controls = [
                ft.Container(
                    content=ft.Row(
                        controls=[
                            theme.body(data, size=12, color=theme.INK_DIM, width=110),
                            theme.body(descricao, size=13, expand=True, max_lines=1,
                                       overflow=ft.TextOverflow.ELLIPSIS),
                            theme.body(usuario, size=11, color=theme.INK_FAINT, width=90,
                                       max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                            theme.display(utils.currencyFormat(valor), size=13, weight=ft.FontWeight.W_500,
                                          width=100, text_align=ft.TextAlign.RIGHT),
                        ],
                        spacing=theme.SPACE_SM,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=ft.padding.symmetric(horizontal=10, vertical=6),
                    bgcolor=theme.SURFACE,
                    border_radius=6,
                )
                for data, descricao, usuario, valor in itens
            ] or [theme.body(f'Nenhuma {titulo.lower()} neste caixa ainda.', size=12, color=theme.INK_DIM)]

            total.value = utils.currencyFormat(sum(float(i[3] or 0) for i in itens))
            dlg.update()

        def _registrar(e=None):
            descricao = (txt_descricao.value or '').strip().upper()

            if not descricao:
                snack(self.page, 'Informe a descrição', erro=True)
                txt_descricao.focus()
                return

            try:
                valor = utils.toFloat(txt_valor.value)
            except Exception:
                valor = 0

            if valor <= 0:
                snack(self.page, 'Informe um valor maior que zero', erro=True)
                txt_valor.focus()
                return

            btn_registrar.disabled = True
            btn_registrar.update()

            try:
                gravar(descricao, round(valor, 2))
            except Exception as ex:
                snack(self.page, f'{titulo} não registrada: {ex}', erro=True)
                return
            finally:
                btn_registrar.disabled = False
                btn_registrar.update()

            txt_descricao.value = ''
            txt_valor.value = ''
            _redesenha()
            snack(self.page, f'{titulo} de {utils.currencyFormat(valor)} registrada')
            txt_descricao.focus()

        btn_registrar.on_click = _registrar
        txt_descricao.on_submit = lambda e: txt_valor.focus()
        txt_valor.on_submit = _registrar

        dlg = ft.AlertDialog(
            bgcolor=theme.SURFACE_RAISED,
            title=theme.display(titulo, size=18),
            content=ft.Container(
                width=620,
                content=ft.Column(
                    controls=[
                        theme.body(explicacao, size=12, color=theme.INK_DIM),
                        theme.body(f'Caixa de {self.info_caixa.USUARIO} · aberto em {self.info_caixa.DATA_ABERTURA}',
                                   size=12, color=theme.INK_FAINT),
                        ft.Row(controls=[txt_descricao, txt_valor], spacing=theme.SPACE_SM,
                               vertical_alignment=ft.CrossAxisAlignment.START),
                        ft.Row(controls=[btn_registrar], alignment=ft.MainAxisAlignment.END),
                        ft.Divider(color=theme.BORDER, height=theme.SPACE_MD),
                        ft.Row(controls=[theme.label(f'Lançamentos deste caixa'), ft.Container(expand=True),
                                         theme.body('Total', size=12, color=theme.INK_DIM), total],
                               vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        lista,
                    ],
                    spacing=theme.SPACE_SM,
                    tight=True,
                ),
            ),
            actions=[ft.TextButton('Fechar', on_click=lambda e: self.page.close(dlg),
                                   style=ft.ButtonStyle(color=theme.INK_DIM))],
        )

        self.page.open(dlg)
        _redesenha()
        txt_descricao.focus()

    # -- fechamento ------------------------------------------------------

    def abre_fechamento(self):
        if not self.aberto:
            snack(self.page, 'Abra o caixa para consultar ou registrar o fechamento', erro=True)
            return

        try:
            self.info_caixa = self.api.getCaixa(self.id_caixa)
        except Exception:
            snack(self.page, 'Erro ao obter os dados do caixa aberto. Tente reiniciar o sistema', erro=True)
            return

        FechamentoDialog(self).abrir()

    def concluido(self):
        """Chamado pelo FechamentoDialog depois de concluir: o caixa sai
        de uso, igual a fechamentoCaixa.concluiResumoFechamento."""
        self._sem_caixa()

        if self.ao_mudar:
            self.ao_mudar()


class FechamentoDialog:
    def __init__(self, caixa: CaixaWidget):
        self.cx = caixa
        self.page = caixa.page
        self.api = caixa.api
        self.id_caixa = caixa.id_caixa
        self.info = caixa.info_caixa
        self.total_final = 0.0

    @property
    def _impressora_num(self) -> int:
        try:
            return int(self.cx.get_prefs().NUMERO_IMPRESSORA)
        except Exception:
            return 0

    def abrir(self):
        try:
            formas = self.api.formasPagtoNoCaixa(self.id_caixa, self._impressora_num)
        except Exception as ex:
            snack(self.page, f'Não foi possível carregar as formas de pagamento do caixa: {ex}', erro=True)
            return

        padrao = next((f for f in formas if 'dinheiro' in f.lower()), formas[0] if formas else None)

        self.combo_forma = dropdown(
            'Forma de pagamento',
            options=[ft.dropdown.Option(key=f, text=f) for f in formas],
            value=padrao,
            width=240,
            on_change=lambda e: self._carrega(),
        )

        self.txt_valor = money_field('Valor contado', value='', width=170, on_submit=lambda e: self._registra())
        self.btn_registrar = primary_button('Registrar fechamento', icon=ft.icons.SAVE, on_click=lambda e: self._registra())

        self.v_abertura = theme.display('R$ 0,00', size=15)
        self.v_vendas = theme.display('R$ 0,00', size=15)
        self.v_desconto = theme.display('R$ 0,00', size=15)
        self.v_sangrias = theme.display('R$ 0,00', size=15, color=theme.DANGER)
        self.v_reforcos = theme.display('R$ 0,00', size=15)
        self.v_total = theme.display('R$ 0,00', size=18, color=theme.SIGNAL)

        def _bloco(rotulo, valor):
            return ft.Container(
                content=ft.Column(controls=[theme.label(rotulo), valor], spacing=4),
                padding=ft.padding.symmetric(horizontal=12, vertical=10),
                bgcolor=theme.SURFACE,
                border_radius=theme.RADIUS_SM,
                border=ft.border.all(1, theme.BORDER),
                expand=True,
            )

        self.registro = ft.Container(visible=False)

        # Altura da lista acompanha a janela, pra linha de impressora /
        # "Concluir" caber sem rolar em telas de 768px de altura.
        self.lista = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO,
                               height=max(140, int((self.page.height or 728) - 500)))
        self.soma = theme.display('', size=15)
        self.loading = loading_ring()

        # Mesma escolha de impressora do salão -- trocar aqui troca lá.
        self.combo_impressora = self.cx.app.novo_combo_impressora(width=300, label='Impressora do resumo')

        self.btn_concluir = primary_button('Concluir fechamento e imprimir', icon=ft.icons.PRINT,
                                           on_click=lambda e: self._conclui())
        self.btn_concluir.visible = False

        cabecalho = theme.body(
            f'Caixa de {self.info.USUARIO} · aberto em {self.info.DATA_ABERTURA} · '
            f'abertura {utils.currencyFormat(self.info.VALOR_ABERTURA)}',
            size=12, color=theme.INK_DIM,
        )

        self.dlg = ft.AlertDialog(
            bgcolor=theme.SURFACE_RAISED,
            title=ft.Row(controls=[theme.display('Fechar caixa', size=18), self.loading],
                         spacing=theme.SPACE_SM),
            content=ft.Container(
                width=min(1000, int((self.page.width or 1100) * 0.9)),
                content=ft.Column(
                    controls=[
                        cabecalho,
                        ft.Row(controls=[self.combo_forma, self.txt_valor, self.btn_registrar],
                               spacing=theme.SPACE_SM, wrap=True,
                               vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        ft.Row(
                            controls=[
                                _bloco('Abertura', self.v_abertura),
                                _bloco('+ Vendas', self.v_vendas),
                                _bloco('Desconto', self.v_desconto),
                                _bloco('− Sangrias', self.v_sangrias),
                                _bloco('+ Reforços', self.v_reforcos),
                                _bloco('= Total esperado', self.v_total),
                            ],
                            spacing=theme.SPACE_SM,
                        ),
                        self.registro,
                        ft.Row(controls=[theme.label('Pagamentos nesta forma'), ft.Container(expand=True),
                                         theme.body('Total pago', size=12, color=theme.INK_DIM), self.soma]),
                        self._cabecalho_lista(),
                        self.lista,
                        ft.Divider(color=theme.BORDER, height=1),
                        ft.Row(
                            controls=[
                                self.combo_impressora,
                                ghost_button('Imprimir resumo', icon=ft.icons.PRINT_OUTLINED,
                                             on_click=lambda e: self._imprime(reimpressao=True)),
                                ft.Container(expand=True),
                                self.btn_concluir,
                            ],
                            spacing=theme.SPACE_SM,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                    ],
                    spacing=theme.SPACE_MD,
                    tight=True,
                    scroll=ft.ScrollMode.AUTO,
                ),
            ),
            actions=[ft.TextButton('Fechar', on_click=lambda e: self.page.close(self.dlg),
                                   style=ft.ButtonStyle(color=theme.INK_DIM))],
        )

        self.page.open(self.dlg)

        if not formas:
            self.lista.controls = [theme.body('Nenhuma venda registrada nesse caixa ainda.', size=12, color=theme.INK_DIM)]
            self.lista.update()
            return

        self._carrega()

    def _cabecalho_lista(self) -> ft.Row:
        def c(t, w=None, expand=None, align=ft.TextAlign.LEFT):
            return ft.Container(theme.label(t), width=w, expand=expand,
                                alignment=ft.alignment.center_right if align == ft.TextAlign.RIGHT else None)

        return ft.Row(
            controls=[
                c('Pedido', 80), c('Data e hora', 130), c('Status', 110), c('Cliente', expand=True),
                c('Total', 100, align=ft.TextAlign.RIGHT), c('Pago', 100, align=ft.TextAlign.RIGHT),
                c('NSU', 120), c('', 110),
            ],
            spacing=theme.SPACE_SM,
        )

    def _set_loading(self, v: bool):
        self.loading.visible = v
        self.loading.update()

    def _carrega(self):
        forma = self.combo_forma.value

        if not forma:
            return

        self._set_loading(True)

        try:
            pagamentos = self.api.listaPagamentosPorForma(self.id_caixa, forma, self._impressora_num)
            totais = self.api.totaisPorFormaPagto(self.id_caixa, forma, self._impressora_num)
            fechamentos = self.api.totaisFechamento(self.id_caixa, forma, self._impressora_num)
        except Exception as ex:
            self._set_loading(False)
            snack(self.page, f'Não foi possível carregar o fechamento: {ex}', erro=True)
            return

        # Mesma conta de fechamentoCaixa.setTotais: abertura só entra no
        # total quando a forma é DINHEIRO.
        abertura = 0.0
        total_final = totais.TOTAL_FINAL

        if (totais.FORMA_PAGTO or '').upper() == 'DINHEIRO':
            abertura = self.info.VALOR_ABERTURA
            total_final += abertura

        self.total_final = total_final

        self.v_abertura.value = utils.currencyFormat(abertura)
        self.v_vendas.value = utils.currencyFormat(totais.TOTAL_PAGTO)
        self.v_desconto.value = utils.currencyFormat(totais.DESCONTO)
        self.v_sangrias.value = utils.currencyFormat(totais.SANGRIA)
        self.v_reforcos.value = utils.currencyFormat(totais.REFORCO)
        self.v_total.value = utils.currencyFormat(total_final)

        self._mostra_registro(fechamentos[0] if fechamentos else None)

        self.lista.controls = [self._linha_pagamento(p) for p in pagamentos] or [
            theme.body('Nenhum pagamento nesta forma.', size=12, color=theme.INK_DIM)
        ]
        self.soma.value = utils.currencyFormat(sum(p.TOTAL_PAGO for p in pagamentos))

        self.dlg.update()
        self._set_loading(False)
        self.txt_valor.focus()

    def _mostra_registro(self, rec):
        if rec is None:
            self.registro.visible = False
            self.btn_concluir.visible = False
            return

        cor = theme.OK if abs(rec.DIFERENCA) < 0.005 else (theme.WARN if rec.DIFERENCA > 0 else theme.DANGER)

        self.registro.content = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.icons.CHECK_CIRCLE_OUTLINE, color=theme.OK, size=18),
                    theme.body(f'Fechamento registrado em {rec.DATA_FECHAMENTO}', size=13),
                    ft.Container(expand=True),
                    theme.body('Contado', size=12, color=theme.INK_DIM),
                    theme.display(utils.currencyFormat(rec.VALOR_FECHAMENTO), size=14),
                    ft.Container(width=theme.SPACE_MD),
                    theme.body('Diferença', size=12, color=theme.INK_DIM),
                    theme.display(utils.currencyFormat(rec.DIFERENCA), size=14, color=cor),
                ],
                spacing=theme.SPACE_SM,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.padding.symmetric(horizontal=12, vertical=10),
            bgcolor=theme.SURFACE,
            border_radius=theme.RADIUS_SM,
            border=ft.border.all(1, theme.OK),
        )
        self.registro.visible = True
        self.btn_concluir.visible = True

    def _linha_pagamento(self, p) -> ft.Row:
        cor_pago = theme.DANGER if p.TOTAL_PAGO < p.TOTAL_PEDIDO else theme.INK

        txt_nsu = text_field('', value=p.CODIGO_NSU or '', width=120, dense=True)

        def _grava_nsu(e, id_pagamento=p.ID_PAGAMENTO):
            try:
                self.api.gravaNSU(id_pagamento, txt_nsu.value or '')
            except Exception as ex:
                snack(self.page, f'Não foi possível gravar o NSU: {ex}', erro=True)

        txt_nsu.on_blur = _grava_nsu
        txt_nsu.on_submit = _grava_nsu

        if p.VALOR_PAGO_STONE > 0.00:
            conferir = ft.Container(theme.body('Conferido', size=12, color=theme.OK, weight=ft.FontWeight.W_600),
                                    width=110)
        else:
            def _confere(e, item=p):
                try:
                    self.api.conferePagamento(item)
                except Exception as ex:
                    snack(self.page, f'Não foi possível conferir: {ex}', erro=True)
                    return
                self._carrega()

            conferir = ft.Container(ghost_button('Conferir', icon=ft.icons.CHECK, on_click=_confere), width=110)

        def c(t, w=None, expand=None, cor=theme.INK, direita=False):
            return ft.Container(
                theme.body(str(t), size=12, color=cor, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                width=w, expand=expand,
                alignment=ft.alignment.center_right if direita else ft.alignment.center_left,
            )

        return ft.Row(
            controls=[
                c(p.NUMERO_PEDIDO, 80), c(p.DATA_HORA, 130, cor=theme.INK_DIM), c(p.STATUS_PEDIDO, 110, cor=theme.INK_DIM),
                c(p.CLIENTE, expand=True),
                c(utils.currencyFormat(p.TOTAL_PEDIDO), 100, direita=True),
                c(utils.currencyFormat(p.TOTAL_PAGO), 100, cor=cor_pago, direita=True),
                txt_nsu, conferir,
            ],
            spacing=theme.SPACE_SM,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def _registra(self):
        forma = self.combo_forma.value

        if not forma:
            snack(self.page, 'Forma de pagamento inválida', erro=True)
            return

        try:
            valor = utils.toFloat(self.txt_valor.value)
        except Exception:
            snack(self.page, 'Informe o valor contado', erro=True)
            return

        if valor <= 0.00:
            snack(self.page, 'Informe um valor maior que zero para registrar o fechamento', erro=True)
            return

        try:
            if not self.api.verificaCaixaAberto(self.id_caixa):
                snack(self.page, 'Esse caixa já consta como fechado', erro=True)
                return

            rec = self.api.gravaFechamentoCaixa(self.id_caixa, forma, valor, round(valor - self.total_final, 2))
        except Exception as ex:
            snack(self.page, f'Não foi possível registrar o fechamento: {ex}', erro=True)
            return

        self.txt_valor.value = ''
        self._mostra_registro(rec)
        self.dlg.update()
        snack(self.page, f'Fechamento de {forma} registrado')

    def _imprime(self, reimpressao: bool = False) -> bool:
        impressora = self.combo_impressora.value

        if not impressora:
            snack(self.page, 'Selecione a impressora para imprimir o fechamento', erro=True)
            return False

        from views.fechamentoPrint import fechamentoPrint
        from views.SangriaPrint import SangriaPrint

        async def _imprimir():
            await fechamentoPrint(self.id_caixa, impressora).printFechamento()
            await SangriaPrint(filtroCAIXA(ID_CAIXA=self.id_caixa), impressora).printSangria()

        try:
            asyncio.run(_imprimir())
        except Exception as ex:
            print(f'[FechamentoDialog] falha ao imprimir: {ex}')
            msg = f'Não foi possível imprimir o fechamento: {ex}' if reimpressao else \
                'Fechamento registrado, mas não foi possível imprimir o resumo agora.'
            snack(self.page, msg, erro=True)
            return False

        if reimpressao:
            snack(self.page, 'Resumo enviado para a impressora')

        return True

    def _conclui(self):
        if not self.combo_impressora.value:
            snack(self.page, 'Selecione a impressora para imprimir o fechamento', erro=True)
            return

        # O fechamento já foi gravado -- falha na impressão não impede a
        # conclusão, só avisa (mesmo comportamento de concluiResumoFechamento).
        self.page.close(self.dlg)
        snack(self.page, 'Aguarde a impressão do fechamento')
        self._imprime()
        self.cx.concluido()
