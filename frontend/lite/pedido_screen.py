"""Tela da mesa (o pedido em consumo) na interface lite.

Substitui o diálogo de abas de views/mesa.py::historicoPedido por uma
tela inteira, com as mesmas três etapas e as mesmas rotas:
- Itens: buscar produto, lançar, excluir; cliente/endereço/transporte;
  adicional (% ou valor), desconto, observação; enviar p/ cozinha;
  pré-conta; salvar.
- Pagamento: lançar/excluir pagamentos (com superTEF quando ligado),
  resumo da conta, troco, impressão/fiscal/TEF, fechar a mesa.
- Nota fiscal: tributo por item, CPF/CNPJ, emitir NFC-e (Zeus) e gerar
  documento.

Esc volta pro salão.
"""

import os
import time
from datetime import datetime

import flet as ft

from lite import theme
from lite.widgets import (
    primary_button, ghost_button, icon_button, text_field, money_field,
    dropdown, checkbox, snack, confirmar, linha_valor, loading_ring,
)

from base.utils import utils
from models.dadosPedido import dadosPedido
from models.listaDeMesa import listaDeMesa
from models.pagamentoPedido import pagamentoPedido


TIPOS_ADICIONAL = ['% geral', 'Valor geral']
MAX_RESULTADOS = 8


def _num(valor, padrao=0.0) -> float:
    try:
        return utils.toFloat(valor if valor not in (None, '') else padrao)
    except Exception:
        return padrao


def _so_digitos(valor: str) -> str:
    return ''.join(c for c in (valor or '') if c.isdigit())


def tempo_desde(data_hora: str) -> str:
    """'14/09/2026 17:52' -> 'há 2h05' (ou '' se não der pra ler)."""
    try:
        inicio = datetime.strptime(str(data_hora).strip()[:16], '%d/%m/%Y %H:%M')
    except Exception:
        return ''

    minutos = int((datetime.now() - inicio).total_seconds() // 60)

    if minutos < 0:
        return ''
    if minutos < 60:
        return f'há {minutos} min'
    if minutos < 60 * 24:
        return f'há {minutos // 60}h{minutos % 60:02d}'

    return f'há {minutos // (60 * 24)}d'


class TelaZeus:
    """Adaptador pro motor Zeus (Zeus/nfceZeus.py), que conversa com "a
    tela" por estes nomes: showAlert, prefs, objHistorico.lbl_Status_NFCe,
    objHistorico.resumeIconNFCe(ok) e objHistorico.atualizaPedidos()."""

    def __init__(self, page: ft.Page, prefs, lbl_status: ft.Text, icone: ft.Icon = None, ao_concluir=None):
        self.page = page
        self.prefs = prefs
        self.lbl_Status_NFCe = lbl_status
        self._icone = icone
        self._ao_concluir = ao_concluir
        self.objHistorico = self
        self.autorizada = None

    def showAlert(self, texto: str):
        snack(self.page, texto, erro=True)

    def resumeIconNFCe(self, ok: bool):
        self.autorizada = bool(ok)

        if self._icone is None:
            return

        self._icone.name = ft.icons.CHECK_CIRCLE if ok else ft.icons.ERROR_OUTLINE
        self._icone.color = theme.OK if ok else theme.DANGER
        self._icone.visible = True

        try:
            self._icone.update()
        except Exception:
            pass

    def atualizaPedidos(self):
        if self._ao_concluir:
            try:
                self._ao_concluir()
            except Exception:
                pass


def emite_nfce(tela: TelaZeus, numero_pedido: int, impressora: str = None):
    """Mesmo motor de historicoPedido.emiteNFCe_Zeus. Bloqueia até a SEFAZ
    responder -- chamar fora da thread de UI (os handlers do Flet já
    rodam em threads). O DANFE sai na impressora escolhida na lite em vez
    da fixa de Zeus/cfg/configNFCe.json (IMPRESSORA)."""
    from Zeus.nfceZeus import NFCeZeus

    emissao = NFCeZeus(tela, numero_pedido)

    if impressora:
        emissao._configOperacional.IMPRESSORA = impressora

    emissao.emitirImprimirNFe()


class PedidoScreen:
    def __init__(self, page: ft.Page, app):
        self.page = page
        self.app = app
        self.api = app.api

        self.mesa: listaDeMesa = None
        self.pedido = None
        self.produtos = []
        self.precos = {}
        self.produto_sel = None
        self.resultados = []
        self.pagamentos = []
        self.restante = 0.0
        self._dirty = False
        self._ocupado = False

        self.content = ft.Container(expand=True)

    # ================================================================
    # abertura / navegação
    # ================================================================

    @property
    def numero(self) -> int:
        return self.mesa.NUMERO_PEDIDO

    def abrir(self, mesa: listaDeMesa, aba: int = 0):
        self.mesa = mesa
        self.pedido = None
        self.produto_sel = None
        self.resultados = []
        self._dirty = False

        self._monta()
        self.app.mostra(self.content)

        self.tabs.selected_index = aba
        self.tabs.update()

        self._carrega_aba(aba)

    def voltar(self):
        if self._dirty:
            self._salva(silencioso=True)

        self.app.mostra_salao()

    def _carrega_aba(self, aba: int):
        if aba == 0:
            self._carrega_itens()
        elif aba == 1:
            self._carrega_pagamento()
        elif aba == 2:
            self._carrega_fiscal()

    def _troca_aba(self, e):
        aba = int(e.data) if e.data not in (None, '') else self.tabs.selected_index

        # Adicional/desconto alterados e não salvos mudariam o total --
        # salva antes de ir pro pagamento/nota pra conta bater com o servidor.
        if aba != 0 and self._dirty:
            self._salva(silencioso=True)

        self._carrega_aba(aba)

    # ================================================================
    # montagem
    # ================================================================

    def _monta(self):
        m = self.mesa

        self.loading = loading_ring()

        try:
            caixas = self.api.listaUltimosCaixas()
        except Exception:
            caixas = []

        opcoes_caixa = [ft.dropdown.Option(key=str(c.ID_ABERTURA), text=c.DATA_ABERTURA) for c in caixas]

        if m.ID_CAIXA and str(m.ID_CAIXA) not in [o.key for o in opcoes_caixa]:
            opcoes_caixa.append(ft.dropdown.Option(key=str(m.ID_CAIXA), text=f'Caixa {m.ID_CAIXA}'))

        self.combo_caixa = dropdown('Caixa do pedido', opcoes_caixa, value=str(m.ID_CAIXA) if m.ID_CAIXA else None,
                                    width=200, on_change=self._muda_caixa, dense=True)

        nome = (m.NOME_MESA or '').strip()

        topo = ft.Container(
            content=ft.Row(
                controls=[
                    ft.IconButton(icon=ft.icons.ARROW_BACK, icon_color=theme.INK, tooltip='Voltar ao salão (Esc)',
                                  on_click=lambda e: self.voltar()),
                    ft.Column(
                        controls=[
                            ft.Row(
                                controls=[
                                    theme.display(f'Mesa {m.MESA}', size=24),
                                    theme.body(nome, size=16, color=theme.INK_DIM) if nome else ft.Container(),
                                ],
                                spacing=theme.SPACE_MD,
                                vertical_alignment=ft.CrossAxisAlignment.END,
                            ),
                            theme.body(
                                ' · '.join(x for x in (f'Pedido {m.NUMERO_PEDIDO}', f'aberta {tempo_desde(m.DATA_HORA)}'
                                                       if tempo_desde(m.DATA_HORA) else '') if x),
                                size=12, color=theme.INK_DIM,
                            ),
                        ],
                        spacing=2,
                    ),
                    self.loading,
                    ft.Container(expand=True),
                    self.combo_caixa,
                    ghost_button('Enviar p/ cozinha', icon=ft.icons.SOUP_KITCHEN_OUTLINED,
                                 on_click=lambda e: self._abre_cozinha()),
                    ghost_button('Pré-conta', icon=ft.icons.RECEIPT_LONG_OUTLINED,
                                 on_click=lambda e: self._pre_conta()),
                ],
                spacing=theme.SPACE_SM,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.padding.only(left=theme.SPACE_SM, right=theme.SPACE_LG, top=theme.SPACE_MD, bottom=theme.SPACE_SM),
        )

        self.tabs = ft.Tabs(
            selected_index=0,
            animation_duration=150,
            on_change=self._troca_aba,
            indicator_color=theme.SIGNAL,
            label_color=theme.INK,
            unselected_label_color=theme.INK_DIM,
            divider_color=theme.BORDER,
            overlay_color=ft.colors.TRANSPARENT,
            tabs=[
                ft.Tab(text='Itens', icon=ft.icons.RESTAURANT_MENU, content=self._monta_itens()),
                ft.Tab(text='Pagamento', icon=ft.icons.PAYMENTS_OUTLINED, content=self._monta_pagamento()),
                ft.Tab(text='Nota fiscal', icon=ft.icons.QR_CODE_2, content=self._monta_fiscal()),
            ],
            expand=True,
        )

        self.content.content = ft.Column(
            controls=[topo, ft.Container(self.tabs, expand=True, padding=ft.padding.symmetric(horizontal=theme.SPACE_LG))],
            spacing=0,
            expand=True,
        )

    def _set_loading(self, v: bool):
        try:
            self.loading.visible = v
            self.loading.update()
        except Exception:
            pass

    def _muda_caixa(self, e):
        try:
            self.api.alteraCaixaDoPedido(self.numero, int(self.combo_caixa.value))
            self.mesa.ID_CAIXA = int(self.combo_caixa.value)
            snack(self.page, 'Caixa do pedido alterado')
        except Exception as ex:
            snack(self.page, f'Não foi possível trocar o caixa do pedido: {ex}', erro=True)

    # ================================================================
    # aba Itens
    # ================================================================

    def _marca_dirty(self, e=None):
        self._dirty = True

    def _monta_itens(self) -> ft.Control:
        self.txt_busca = text_field('Buscar produto', hint_text='Nome, código ou código de barras',
                                    prefix_icon=ft.icons.SEARCH, expand=True,
                                    on_change=lambda e: self._filtra(), on_submit=lambda e: self._escolhe_primeiro())
        self.lista_resultados = ft.Column(spacing=2, visible=False)

        self.lbl_produto = theme.body('Nenhum produto selecionado', size=13, color=theme.INK_FAINT,
                                      max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, expand=True)
        self.txt_qtde = text_field('Qtde', value='1', width=90, text_align=ft.TextAlign.RIGHT,
                                   on_submit=lambda e: self.txt_preco.focus())
        self.txt_preco = money_field('Preço', value='', width=120, on_submit=lambda e: self._adiciona_item())
        self.btn_add = primary_button('Lançar', icon=ft.icons.ADD, on_click=lambda e: self._adiciona_item())

        self.lista_itens = ft.Column(spacing=0, scroll=ft.ScrollMode.AUTO, expand=True)
        self.lbl_total_itens = theme.display('R$ 0,00', size=22)
        self.lbl_qtd_itens = theme.body('', size=12, color=theme.INK_DIM)

        esquerda = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(controls=[self.txt_busca]),
                    self.lista_resultados,
                    ft.Row(
                        controls=[
                            ft.Icon(ft.icons.LOCAL_DINING, size=16, color=theme.INK_FAINT),
                            self.lbl_produto, self.txt_qtde, self.txt_preco, self.btn_add,
                        ],
                        spacing=theme.SPACE_SM,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Divider(color=theme.BORDER, height=theme.SPACE_LG),
                    ft.Row(controls=[theme.label('Consumo da mesa'), ft.Container(expand=True), self.lbl_qtd_itens]),
                    self.lista_itens,
                    ft.Divider(color=theme.BORDER, height=1),
                    ft.Row(controls=[theme.body('Produtos', size=13, color=theme.INK_DIM), ft.Container(expand=True),
                                     self.lbl_total_itens]),
                ],
                spacing=theme.SPACE_SM,
                expand=True,
            ),
            bgcolor=theme.SURFACE,
            border=ft.border.all(1, theme.BORDER),
            border_radius=theme.RADIUS_MD,
            padding=theme.SPACE_LG,
            expand=3,
        )

        # -- conta / cliente ----------------------------------------------

        self.cb_tipo_adicional = dropdown('Adicional', [ft.dropdown.Option(t) for t in TIPOS_ADICIONAL],
                                          value=TIPOS_ADICIONAL[0], width=150, on_change=self._marca_dirty)
        self.txt_adicional = money_field('Valor adicional', value=0, expand=True, on_change=self._marca_dirty)
        self.txt_desconto = money_field('Desconto', value=0, expand=True, on_change=self._marca_dirty)
        self.txt_obs = text_field('Dados adicionais', multiline=True, on_change=self._marca_dirty)

        def _par(rotulo, buscar, alterar):
            txt = text_field(f'Buscar {rotulo}', width=150, dense=True, on_change=lambda e: buscar())
            combo = dropdown(rotulo.capitalize(), [], expand=True, dense=True, on_change=alterar)
            return txt, combo

        self.txt_cliente, self.cb_cliente = _par('cliente', self._busca_cliente, self._muda_cliente)
        self.txt_endereco, self.cb_endereco = _par('endereço', self._busca_endereco, self._marca_dirty)
        self.txt_transporte, self.cb_transporte = _par('transporte', self._busca_transporte, self._marca_dirty)

        cliente_entrega = ft.ExpansionTile(
            title=theme.body('Cliente e entrega', size=13, weight=ft.FontWeight.W_600),
            subtitle=theme.body('Opcional na mesa', size=11, color=theme.INK_DIM),
            leading=ft.Icon(ft.icons.PERSON_OUTLINE, color=theme.INK_DIM, size=18),
            icon_color=theme.INK_DIM,
            collapsed_icon_color=theme.INK_DIM,
            tile_padding=ft.padding.symmetric(horizontal=4),
            controls_padding=ft.padding.only(top=theme.SPACE_SM),
            shape=ft.RoundedRectangleBorder(radius=theme.RADIUS_SM),
            collapsed_shape=ft.RoundedRectangleBorder(radius=theme.RADIUS_SM),
            controls=[
                ft.Column(
                    controls=[
                        ft.Row([self.txt_cliente, self.cb_cliente], spacing=theme.SPACE_SM),
                        ft.Row([self.txt_endereco, self.cb_endereco], spacing=theme.SPACE_SM),
                        ft.Row([self.txt_transporte, self.cb_transporte], spacing=theme.SPACE_SM),
                    ],
                    spacing=theme.SPACE_SM,
                )
            ],
        )

        direita = ft.Container(
            content=ft.Column(
                controls=[
                    theme.label('Conta'),
                    ft.Row([self.cb_tipo_adicional, self.txt_adicional], spacing=theme.SPACE_SM),
                    ft.Row([self.txt_desconto], spacing=theme.SPACE_SM),
                    self.txt_obs,
                    cliente_entrega,
                    ft.Row(
                        controls=[
                            ghost_button('Salvar', icon=ft.icons.SAVE_OUTLINED, on_click=lambda e: self._salva()),
                            primary_button('Salvar e ir para o pagamento  (F3)', icon=ft.icons.ARROW_FORWARD,
                                           expand=True, on_click=lambda e: self._salva_e_paga()),
                        ],
                        spacing=theme.SPACE_SM,
                    ),
                ],
                spacing=theme.SPACE_MD,
                expand=True,
                scroll=ft.ScrollMode.AUTO,
            ),
            bgcolor=theme.SURFACE,
            border=ft.border.all(1, theme.BORDER),
            border_radius=theme.RADIUS_MD,
            padding=theme.SPACE_LG,
            expand=2,
        )

        return ft.Container(
            content=ft.Row(controls=[esquerda, direita], spacing=theme.SPACE_LG,
                           vertical_alignment=ft.CrossAxisAlignment.STRETCH, expand=True),
            padding=ft.padding.only(top=theme.SPACE_LG, bottom=theme.SPACE_LG),
            expand=True,
        )

    def _carrega_itens(self):
        self._set_loading(True)

        try:
            self.pedido = self.api.getPedido(self.numero)
        except Exception as ex:
            self._set_loading(False)
            snack(self.page, f'Não foi possível carregar o pedido: {ex}', erro=True)
            return

        p = self.pedido

        self._desenha_itens()

        # O banco também tem pedidos com TIPO_ADICIONAL = 'R$' (lançados por
        # outro app). O app atual preserva esse valor ao salvar -- aqui
        # também: entra como opção em vez de virar '% geral'.
        tipos = list(TIPOS_ADICIONAL)

        if p.TIPO_ADICIONAL and p.TIPO_ADICIONAL not in tipos:
            tipos.append(p.TIPO_ADICIONAL)

        self.cb_tipo_adicional.options = [
            ft.dropdown.Option(key=t, text='Valor (R$)' if t == 'R$' else t) for t in tipos
        ]
        self.cb_tipo_adicional.value = p.TIPO_ADICIONAL or TIPOS_ADICIONAL[0]
        self.txt_adicional.value = _fmt(p.VALOR_ADICIONAL)
        self.txt_desconto.value = _fmt(p.VALOR_DESCONTO)
        self.txt_obs.value = p.INFO_ADICIONAL or ''

        try:
            dados = self.api.getDadosClienteEnderecoTransporte(p)
            self._popula(self.cb_cliente, dados.ID_CLIENTE, dados.NOME_CLIENTE)
            self._popula(self.cb_endereco, dados.ID_ENDERECO, dados.ENDERECO)
            self._popula(self.cb_transporte, dados.ID_TRANSPORTE, dados.NOME_TRANSPORTE)
        except Exception as ex:
            print(f'[PedidoScreen] cliente/endereço/transporte: {ex}')

        for t in (self.txt_cliente, self.txt_endereco, self.txt_transporte):
            t.value = ''

        self._dirty = False
        self.content.update()

        if not self.produtos:
            try:
                self.produtos, self.precos = self.api.getListaDeProdutos()
            except Exception as ex:
                snack(self.page, f'Não foi possível carregar os produtos: {ex}', erro=True)

        self._set_loading(False)
        self.txt_busca.focus()

    def _popula(self, combo: ft.Dropdown, chave, texto):
        combo.options = [ft.dropdown.Option(key=str(chave), text=texto or '')]
        combo.value = str(chave)

    def _desenha_itens(self):
        itens = self.pedido.ITEMS if self.pedido else []

        def _linha(item, idx):
            return ft.Container(
                content=ft.Row(
                    controls=[
                        theme.body(f'{item.QTDE}×', size=13, color=theme.INK_DIM, width=40),
                        theme.body(item.DESCRICAO_PRODUTO, size=13, expand=True, max_lines=2,
                                   overflow=ft.TextOverflow.ELLIPSIS),
                        theme.body(item.DATA_HORA or '', size=11, color=theme.INK_FAINT, width=105,
                                   text_align=ft.TextAlign.RIGHT, tooltip='Lançado em'),
                        theme.body(utils.currencyFormat(item.PRECO), size=12, color=theme.INK_FAINT, width=90,
                                   text_align=ft.TextAlign.RIGHT),
                        theme.display(utils.currencyFormat(item.TOTAL), size=14, weight=ft.FontWeight.W_500,
                                      width=100, text_align=ft.TextAlign.RIGHT),
                        icon_button(ft.icons.DELETE_OUTLINE, 'Excluir item', cor=theme.INK_FAINT,
                                    on_click=lambda e, it=item: self._exclui_item(it)),
                    ],
                    spacing=theme.SPACE_SM,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=ft.padding.symmetric(horizontal=8, vertical=4),
                bgcolor=theme.SURFACE_RAISED if idx % 2 else None,
                border_radius=6,
            )

        self.lista_itens.controls = [_linha(it, i) for i, it in enumerate(itens)] or [
            ft.Container(
                theme.body('Nenhum item lançado. Busque um produto acima para começar.', size=13, color=theme.INK_DIM),
                padding=theme.SPACE_LG,
            )
        ]

        total = sum(it.TOTAL for it in itens)
        qtd = sum(it.QTDE for it in itens)

        self.lbl_total_itens.value = utils.currencyFormat(total)
        self.lbl_qtd_itens.value = f'{qtd} {"item" if qtd == 1 else "itens"}' if itens else ''

    # -- busca de produto --------------------------------------------

    def _filtra(self):
        texto = (self.txt_busca.value or '').strip()

        if not texto:
            self.resultados = []
        else:
            exatos = [p for p in self.produtos if texto in (p.CODIGO_PRODUTO, p.CODIGO_EAN)]

            if exatos:
                self.resultados = exatos
            else:
                termos = texto.upper().split()
                self.resultados = [
                    p for p in self.produtos
                    if all(t in p.DESCRICAO_PRODUTO.upper() for t in termos)
                ]

        self._desenha_resultados()

    def _desenha_resultados(self):
        mostrados = self.resultados[:MAX_RESULTADOS]

        def _linha(p, primeiro):
            preco = self.precos.get(p.ID_PRODUTO, 0.0)

            return ft.Container(
                content=ft.Row(
                    controls=[
                        theme.body(p.DESCRICAO_PRODUTO, size=13, expand=True, max_lines=1,
                                   overflow=ft.TextOverflow.ELLIPSIS),
                        theme.body(p.CODIGO_PRODUTO, size=11, color=theme.INK_FAINT),
                        theme.display(utils.currencyFormat(preco), size=13, weight=ft.FontWeight.W_500),
                    ],
                    spacing=theme.SPACE_MD,
                ),
                padding=ft.padding.symmetric(horizontal=10, vertical=7),
                border_radius=6,
                bgcolor=theme.SIGNAL_SOFT if primeiro else theme.SURFACE_RAISED,
                border=ft.border.all(1, theme.SIGNAL if primeiro else theme.SURFACE_RAISED),
                on_click=lambda e, prod=p: self._seleciona(prod),
                ink=True,
            )

        controles = [_linha(p, i == 0) for i, p in enumerate(mostrados)]

        resto = len(self.resultados) - len(mostrados)

        if resto > 0:
            controles.append(theme.body(f'+ {resto} produtos -- continue digitando para refinar', size=11,
                                        color=theme.INK_FAINT))

        if (self.txt_busca.value or '').strip() and not self.resultados:
            controles = [theme.body('Nenhum produto encontrado', size=12, color=theme.INK_DIM)]

        self.lista_resultados.controls = controles
        self.lista_resultados.visible = bool(controles)
        self.lista_resultados.update()

    def _escolhe_primeiro(self):
        if self.resultados:
            self._seleciona(self.resultados[0])
        elif self.produto_sel:
            self.txt_qtde.focus()

    def _seleciona(self, produto):
        self.produto_sel = produto

        preco = self.api.getPrecoProduto(produto.ID_PRODUTO)

        if preco is None:
            preco = self.precos.get(produto.ID_PRODUTO, 0.0)
        else:
            self.precos[produto.ID_PRODUTO] = preco

        self.lbl_produto.value = produto.DESCRICAO_PRODUTO
        self.lbl_produto.color = theme.INK
        self.txt_preco.value = _fmt(preco)
        self.txt_qtde.value = '1'

        self.resultados = []
        self.lista_resultados.controls = []
        self.lista_resultados.visible = False

        self.content.update()
        self.txt_qtde.focus()

    def _adiciona_item(self):
        if self.produto_sel is None:
            snack(self.page, 'Escolha o produto antes de lançar', erro=True)
            self.txt_busca.focus()
            return

        try:
            qtde = int(float(str(self.txt_qtde.value).replace(',', '.')))
        except Exception:
            qtde = 0

        if qtde <= 0:
            snack(self.page, 'Quantidade inválida', erro=True)
            self.txt_qtde.focus()
            return

        preco = _num(self.txt_preco.value, -1)

        if preco <= 0.00:
            snack(self.page, 'Preço inválido', erro=True)
            self.txt_preco.focus()
            return

        try:
            self.api.addItem(self.numero, self.produto_sel.ID_PRODUTO, qtde, preco)
            self.pedido = self.api.getPedido(self.numero)
        except Exception as ex:
            snack(self.page, f'Não foi possível lançar o item: {ex}', erro=True)
            return

        self._desenha_itens()

        self.txt_qtde.value = '1'
        self.txt_preco.value = _fmt(self.precos.get(self.produto_sel.ID_PRODUTO, preco))
        self.txt_busca.value = ''

        self.content.update()
        self.txt_busca.focus()

    def _exclui_item(self, item):
        descricao = item.DESCRICAO_PRODUTO if len(item.DESCRICAO_PRODUTO) <= 40 else f'{item.DESCRICAO_PRODUTO[:40]}...'

        def _excluir():
            try:
                self.api.deletaItemPedido(item.NUMERO_ITEM)
                self.pedido = self.api.getPedido(self.numero)
            except Exception as ex:
                snack(self.page, f'Não foi possível excluir o item: {ex}', erro=True)
                return

            self._desenha_itens()
            self.lista_itens.update()
            self.lbl_total_itens.update()
            self.lbl_qtd_itens.update()
            snack(self.page, 'Item excluído')

        confirmar(self.page, 'Excluir item', f'{item.QTDE}× {descricao}', 'Excluir item', _excluir, perigo=True)

    # -- cliente / endereço / transporte --------------------------------

    def _busca_cliente(self):
        filtro = (self.txt_cliente.value or '').strip()

        if not filtro:
            return

        try:
            lista = self.api.buscaCliente(filtro)
        except Exception as ex:
            snack(self.page, f'Erro ao buscar clientes: {ex}', erro=True)
            return

        self.cb_cliente.options = [
            ft.dropdown.Option(key=str(c.ID_CLIENTE), text=f'{c.NOME_CLIENTE}, Tel.: {c.TELEFONE_CLIENTE}') for c in lista
        ]

        if lista:
            self.cb_cliente.value = str(lista[0].ID_CLIENTE)

        self.cb_cliente.update()
        self._dirty = True

        if lista:
            self._busca_endereco()

    def _muda_cliente(self, e=None):
        self._dirty = True
        self._busca_endereco()

    def _busca_endereco(self):
        try:
            id_cliente = int(self.cb_cliente.value)
        except Exception:
            return

        try:
            lista = self.api.buscaEndereco(id_cliente, self.txt_endereco.value or '')
        except Exception as ex:
            snack(self.page, f'Erro ao buscar endereços: {ex}', erro=True)
            return

        self.cb_endereco.options = [
            ft.dropdown.Option(key=str(x.ID_ENDERECO), text=' '.join((x.ENDERECO, x.NUMERO_ENDERECO, x.COMPLEMENTO_ENDERECO)))
            for x in lista
        ]

        if lista:
            self.cb_endereco.value = str(lista[0].ID_ENDERECO)

        self.cb_endereco.update()
        self._dirty = True

    def _busca_transporte(self):
        filtro = (self.txt_transporte.value or '').strip()

        if not filtro:
            return

        try:
            lista = self.api.buscaTransporte(filtro)
        except Exception as ex:
            snack(self.page, f'Erro ao buscar transportes: {ex}', erro=True)
            return

        self.cb_transporte.options = [ft.dropdown.Option(key=str(t.ID_TRANSPORTE), text=t.NOME_TRANSPORTE) for t in lista]

        if lista:
            self.cb_transporte.value = str(lista[0].ID_TRANSPORTE)

        self.cb_transporte.update()
        self._dirty = True

    # -- salvar ----------------------------------------------------------

    def _dados_pedido(self, silencioso: bool = False):
        """Mesmas validações de historicoPedido.validaPedido."""
        def _erro(msg):
            if not silencioso:
                snack(self.page, msg, erro=True)
            return None

        try:
            id_cliente = int(self.cb_cliente.value)
        except Exception:
            return _erro('Selecione o cliente antes de salvar')

        try:
            id_endereco = int(self.cb_endereco.value)
        except Exception:
            return _erro('Selecione o endereço do cliente antes de salvar')

        try:
            id_transporte = int(self.cb_transporte.value)
        except Exception:
            id_transporte = 0

        try:
            adicional = utils.toFloat(self.txt_adicional.value or 0)
        except Exception:
            return _erro('Valor adicional inválido')

        try:
            desconto = utils.toFloat(self.txt_desconto.value or 0)
        except Exception:
            return _erro('Valor de desconto inválido')

        itens = self.pedido.ITEMS if self.pedido else []

        return dadosPedido(
            NUMERO_PEDIDO=self.numero,
            ID_CLIENTE=id_cliente,
            ID_ENDERECO=id_endereco,
            ID_TRANSPORTE=id_transporte,
            TAXA_ENTREGA=0,
            ADICIONAL=adicional,
            DESCONTO=desconto,
            INFO_ADICIONAL=self.txt_obs.value or '',
            TOTAL_PRODUTOS=round(sum(it.TOTAL for it in itens), 2),
            TIPO_ADICIONAL=self.cb_tipo_adicional.value or TIPOS_ADICIONAL[0],
        )

    def _salva(self, silencioso: bool = False) -> bool:
        if self.pedido is None:
            return True

        dados = self._dados_pedido(silencioso)

        if dados is None:
            return False

        try:
            self.api.savePedido(dados)
        except Exception as ex:
            snack(self.page, f'Não foi possível salvar o pedido: {ex}', erro=True)
            return False

        self._dirty = False

        if not silencioso:
            snack(self.page, 'Pedido salvo')

        return True

    def _salva_e_paga(self):
        if not self._salva(silencioso=True):
            self._dados_pedido()  # repete a validação só pra mostrar o motivo
            return

        self.tabs.selected_index = 1
        self.tabs.update()
        self._carrega_pagamento()

    # -- adicional calculado (pré-conta / cozinha) -----------------------

    def _adicional_desconto(self):
        """Mesmo cálculo de mesa.enviaPedidoCozinha / historicoPedido.
        imprimePreConta: com '% geral' o adicional é % sobre o total de
        produtos do servidor."""
        desconto = _num(self.txt_desconto.value) if self.pedido else 0.0
        adicional = _num(self.txt_adicional.value) if self.pedido else 0.0

        if self.pedido is None:
            return self.mesa.VALOR_ADICIONAL, self.mesa.DESCONTO

        if self.cb_tipo_adicional.value == '% geral':
            try:
                total_produtos = self.api.getTotalPedido(self.numero).TOTAL_PRODUTOS
                adicional = round(total_produtos * adicional / 100, 2)
            except Exception:
                pass

        return adicional, desconto

    def _pre_conta(self):
        if self._dirty:
            self._salva(silencioso=True)

        adicional, desconto = self._adicional_desconto()

        if self.app.imprime_pre_conta(self.mesa.MESA, self.mesa.NOME_MESA, self.numero, adicional, desconto):
            snack(self.page, f'Pré-conta impressa em {self.app.impressora}')

    # -- cozinha -----------------------------------------------------------

    def _abre_cozinha(self):
        if not self.app.caixa.exige_aberto():
            return

        try:
            itens = self.api.getItensImpressaoCozinha(self.numero)
        except Exception as ex:
            snack(self.page, f'Não foi possível carregar os itens: {ex}', erro=True)
            return

        if not itens:
            snack(self.page, 'Nenhum item para enviar à cozinha')
            return

        caixas = [checkbox(it.DESCRICAO_PRODUTO, False) for it in itens]

        def _alterna(e):
            for c in caixas:
                c.value = not c.value
            dlg.update()

        def _enviar(e):
            ids = [it.ID_ATENDIMENTO for it, c in zip(itens, caixas) if c.value]

            if not ids:
                snack(self.page, 'Selecione 1 ou mais itens para enviar à cozinha', erro=True)
                return

            if not self.app.impressora:
                snack(self.page, 'Escolha a impressora no topo da tela', erro=True)
                return

            adicional, desconto = self._adicional_desconto()

            try:
                self.api.registraEnvioCozinha(ids, self.numero, adicional, desconto)

                if self.pedido is None:
                    self.pedido = self.api.getPedido(self.numero)
            except Exception as ex:
                snack(self.page, f'Não foi possível enviar para a cozinha: {ex}', erro=True)
                return

            # getItensImpressaoCozinha devolve NUMERO_ITEM no campo ID_ATENDIMENTO.
            qtde_por_item = {it.NUMERO_ITEM: it.QTDE for it in self.pedido.ITEMS}
            selecionados = [
                (qtde_por_item.get(it.ID_ATENDIMENTO, 1), it.DESCRICAO_PRODUTO)
                for it, c in zip(itens, caixas) if c.value
            ]

            if not self.app.imprime_cozinha(self.mesa.MESA, self.mesa.NOME_MESA, self.numero, selecionados):
                return

            self.page.close(dlg)
            snack(self.page, f'{len(ids)} {"item enviado" if len(ids) == 1 else "itens enviados"} para a cozinha '
                             f'({self.app.impressora})')

        dlg = ft.AlertDialog(
            bgcolor=theme.SURFACE_RAISED,
            title=theme.display('Enviar para a cozinha', size=18),
            content=ft.Container(
                width=520,
                content=ft.Column(
                    controls=[
                        ghost_button('Marcar / desmarcar todos', icon=ft.icons.CHECKLIST, on_click=_alterna),
                        ft.Column(controls=caixas, spacing=0, scroll=ft.ScrollMode.AUTO, height=min(420, 44 * len(caixas) + 8)),
                    ],
                    spacing=theme.SPACE_SM,
                    tight=True,
                ),
            ),
            actions=[
                ft.TextButton('Voltar', on_click=lambda e: self.page.close(dlg), style=ft.ButtonStyle(color=theme.INK_DIM)),
                primary_button('Enviar itens selecionados', icon=ft.icons.SOUP_KITCHEN, on_click=_enviar),
            ],
        )

        self.page.open(dlg)

    # ================================================================
    # aba Pagamento
    # ================================================================

    def _monta_pagamento(self) -> ft.Control:
        prefs = self.app.prefs

        self.forma_sel = None
        self.formas_row = ft.Row(spacing=theme.SPACE_SM, wrap=True, run_spacing=theme.SPACE_SM)
        self.txt_valor_pago = money_field('Valor', value='', width=180, on_submit=lambda e: self._lanca_pagamento())
        self.btn_lancar = primary_button('Lançar pagamento', icon=ft.icons.ADD, on_click=lambda e: self._lanca_pagamento())
        self.lbl_tef = theme.body('', size=12, color=theme.WARN, visible=False)

        self.lista_pagamentos = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, expand=True)

        self.ck_impressao = checkbox('Imprimir pedido', prefs.IMPRESSAO_PEDIDO, on_change=self._grava_prefs)
        self.ck_fiscal = checkbox('Emitir NFC-e', prefs.IMPRESSAO_FISCAL, on_change=self._grava_prefs)
        self.ck_tef = checkbox('TEF (maquininha)', prefs.TEF, on_change=self._grava_prefs)
        self.cb_impressora = self.app.novo_combo_impressora(width=260)

        self.v_produtos = linha_valor('Produtos', 'R$ 0,00')
        self.v_adicional = linha_valor('Adicional', 'R$ 0,00')
        self.v_desconto = linha_valor('Desconto', 'R$ 0,00')
        self.v_total = linha_valor('Total da conta', 'R$ 0,00', destaque=True)
        self.v_pago = linha_valor('Pago', 'R$ 0,00', cor=theme.OK)
        self.v_restante = linha_valor('Falta pagar', 'R$ 0,00', destaque=True)
        self.v_troco = linha_valor('Troco', 'R$ 0,00', cor=theme.WARN, destaque=True)
        self.v_troco.visible = False

        self.barra_pago = ft.ProgressBar(value=0, color=theme.OK, bgcolor=theme.SURFACE_RAISED, height=6,
                                         border_radius=3)

        self.btn_fechar_mesa = primary_button('Fechar mesa', icon=ft.icons.CHECK, expand=True, disabled=True,
                                              on_click=lambda e: self._fecha_mesa())

        esquerda = ft.Container(
            content=ft.Column(
                controls=[
                    theme.label('Forma de pagamento'),
                    self.formas_row,
                    ft.Row(controls=[self.txt_valor_pago, self.btn_lancar], spacing=theme.SPACE_SM,
                           vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    self.lbl_tef,
                    ft.Divider(color=theme.BORDER, height=theme.SPACE_LG),
                    theme.label('Pagamentos lançados'),
                    self.lista_pagamentos,
                    ft.Divider(color=theme.BORDER, height=1),
                    ft.Row(controls=[self.ck_impressao, self.ck_fiscal, self.ck_tef, ft.Container(expand=True),
                                     self.cb_impressora],
                           vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ],
                spacing=theme.SPACE_SM,
                expand=True,
            ),
            bgcolor=theme.SURFACE,
            border=ft.border.all(1, theme.BORDER),
            border_radius=theme.RADIUS_MD,
            padding=theme.SPACE_LG,
            expand=3,
        )

        direita = ft.Container(
            content=ft.Column(
                controls=[
                    theme.label('Resumo da conta'),
                    self.v_produtos, self.v_adicional, self.v_desconto,
                    ft.Divider(color=theme.BORDER, height=1),
                    self.v_total,
                    self.v_pago,
                    self.barra_pago,
                    self.v_restante,
                    self.v_troco,
                    ft.Container(expand=True),
                    self.btn_fechar_mesa,
                ],
                spacing=theme.SPACE_MD,
                expand=True,
            ),
            bgcolor=theme.SURFACE,
            border=ft.border.all(1, theme.BORDER),
            border_radius=theme.RADIUS_MD,
            padding=theme.SPACE_LG,
            expand=2,
        )

        return ft.Container(
            content=ft.Row(controls=[esquerda, direita], spacing=theme.SPACE_LG,
                           vertical_alignment=ft.CrossAxisAlignment.STRETCH, expand=True),
            padding=ft.padding.only(top=theme.SPACE_LG, bottom=theme.SPACE_LG),
            expand=True,
        )

    def _grava_prefs(self, e=None):
        p = self.app.prefs
        p.IMPRESSAO_PEDIDO = bool(self.ck_impressao.value)
        p.IMPRESSAO_FISCAL = bool(self.ck_fiscal.value)
        p.TEF = bool(self.ck_tef.value)
        self.app.grava_prefs()

    def _desenha_formas(self):
        formas = self.app.formas_pagto()

        if self.forma_sel is None and formas:
            self.forma_sel = formas[0]

        def _chip(f):
            ativo = self.forma_sel is not None and f.ID_FORMA == self.forma_sel.ID_FORMA

            return ft.Container(
                content=theme.body(f.DESCRICAO_FORMA, size=13, weight=ft.FontWeight.W_600,
                                   color='#1A1208' if ativo else theme.INK),
                padding=ft.padding.symmetric(horizontal=14, vertical=10),
                bgcolor=theme.SIGNAL if ativo else theme.SURFACE_RAISED,
                border=ft.border.all(1, theme.SIGNAL if ativo else theme.BORDER),
                border_radius=theme.RADIUS_SM,
                on_click=lambda e, forma=f: self._escolhe_forma(forma),
                ink=True,
            )

        self.formas_row.controls = [_chip(f) for f in formas] or [
            theme.body('Nenhuma forma de pagamento cadastrada', size=12, color=theme.DANGER)
        ]

    def _escolhe_forma(self, forma):
        self.forma_sel = forma
        self._desenha_formas()
        self.formas_row.update()
        self.txt_valor_pago.focus()

    def _carrega_pagamento(self):
        self._set_loading(True)
        self._desenha_formas()

        try:
            self.pagamentos = self.api.listaPagamentos(self.numero)
            total = self.api.getTotalPedido(self.numero)
        except Exception as ex:
            self._set_loading(False)
            snack(self.page, f'Não foi possível carregar os pagamentos: {ex}', erro=True)
            return

        self._desenha_pagamentos()

        # Mesma conta de historicoPedido.calculaRestanteAPagar.
        a_pagar = (total.TOTAL_PRODUTOS + total.VALOR_ADICIONAL) - total.VALOR_DESCONTO
        pago = sum(p.VALOR_PAGO for p in self.pagamentos)
        restante = round(a_pagar - pago, 2)
        troco = 0.0

        if restante < 0.00:
            troco = -restante
            restante = 0.0

        self.restante = restante

        def _set(linha: ft.Row, valor, cor=None):
            linha.controls[2].value = utils.currencyFormat(valor)
            if cor:
                linha.controls[2].color = cor

        _set(self.v_produtos, total.TOTAL_PRODUTOS)
        _set(self.v_adicional, total.VALOR_ADICIONAL)
        _set(self.v_desconto, total.VALOR_DESCONTO)
        _set(self.v_total, a_pagar)
        _set(self.v_pago, pago)
        _set(self.v_restante, restante, theme.DANGER if restante > 0 else theme.OK)
        _set(self.v_troco, troco)
        self.v_troco.visible = troco > 0

        self.barra_pago.value = min(1.0, pago / a_pagar) if a_pagar > 0 else (1.0 if pago > 0 else 0)

        self.btn_fechar_mesa.disabled = restante > 0.00
        self.btn_fechar_mesa.text = 'Fechar mesa' if restante <= 0 else f'Fechar mesa (falta {utils.currencyFormat(restante)})'

        self.txt_valor_pago.value = _fmt(restante)

        self.content.update()
        self._set_loading(False)

        if restante <= 0.00 and a_pagar > 0:
            self.btn_fechar_mesa.focus()
        else:
            self.txt_valor_pago.focus()

    def _desenha_pagamentos(self):
        def _linha(p):
            aut = (p.CODIGO_AUTORIZACAO or '').replace('None', '')

            return ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Icon(ft.icons.PAYMENTS_OUTLINED, size=16, color=theme.INK_DIM),
                        theme.body(p.DESCRICAO_FORMA, size=13, weight=ft.FontWeight.W_600, expand=True),
                        theme.body(aut, size=11, color=theme.INK_FAINT) if aut else ft.Container(),
                        theme.body(p.DATA_HORA or '', size=11, color=theme.INK_FAINT, tooltip='Lançado em')
                        if p.DATA_HORA else ft.Container(),
                        theme.display(utils.currencyFormat(p.VALOR_PAGO), size=14, weight=ft.FontWeight.W_500),
                        icon_button(ft.icons.DELETE_OUTLINE, 'Excluir pagamento', cor=theme.INK_FAINT,
                                    on_click=lambda e, idp=p.ID_PAGAMENTO: self._exclui_pagamento(idp)),
                    ],
                    spacing=theme.SPACE_SM,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=ft.padding.symmetric(horizontal=10, vertical=4),
                bgcolor=theme.SURFACE_RAISED,
                border_radius=6,
            )

        self.lista_pagamentos.controls = [_linha(p) for p in self.pagamentos] or [
            theme.body('Nenhum pagamento lançado ainda.', size=12, color=theme.INK_DIM)
        ]

    def _lanca_pagamento(self):
        if self._ocupado:
            return

        if self.forma_sel is None:
            snack(self.page, 'Selecione uma forma de pagamento antes de lançar', erro=True)
            return

        valor = _num(self.txt_valor_pago.value, 0)

        if valor <= 0:
            snack(self.page, 'Informe o valor do pagamento', erro=True)
            self.txt_valor_pago.focus()
            return

        rec = pagamentoPedido(
            NUMERO_PEDIDO=self.numero,
            ID_PAGAMENTO=0,
            ID_FORMA=int(self.forma_sel.ID_FORMA),
            DESCRICAO_FORMA=self.forma_sel.DESCRICAO_FORMA,
            VALOR_PAGO=valor,
            CODIGO_AUTORIZACAO='',
            BANDEIRA='',
            DATA_AUTORIZACAO='01/01/1901 00:00',
        )

        formas_tef = [f.lower() for f in (self.app.superTEF.formasPagto or [])]

        if self.app.prefs.TEF and rec.DESCRICAO_FORMA.lower() in formas_tef:
            if not self._paga_no_tef(rec):
                return

        try:
            self.api.addItemPagamento(rec)
        except Exception as ex:
            snack(self.page, f'Não foi possível lançar o pagamento: {ex}', erro=True)
            return

        self._carrega_pagamento()

    def _paga_no_tef(self, rec: pagamentoPedido) -> bool:
        """superTEF -- mesmo fluxo de historicoPedido.addItemPagamento /
        enviaPagamentoSuperTEF (consulta a cada 4s por até ~2 min)."""
        from superTEF.models.paymentResponse import payment_Response, pedidoPagamento_SuperTEF
        from superTEF.views.payment import payment_SuperTEF

        self._ocupado = True
        self.btn_lancar.disabled = True
        self.btn_fechar_mesa.disabled = True
        self.lbl_tef.value = f'Aguardando o pagamento de {utils.currencyFormat(rec.VALOR_PAGO)} na maquininha...'
        self.lbl_tef.visible = True
        self.content.update()

        resposta = None

        try:
            pag = payment_SuperTEF()
            envio = pag.solicitaPagamento(
                pag=pedidoPagamento_SuperTEF(NUMERO_PEDIDO=0, FORMA_PAGTO=rec.DESCRICAO_FORMA, VALOR_PAGO=rec.VALOR_PAGO),
                terminal=self.app.superTEF,
            )

            seg = 0

            while True:
                resposta = pag.getRespostaPagamento(envio)

                if resposta.payment_status in (4, 5):
                    break

                time.sleep(4)
                seg += 2

                if seg > 60:
                    break
        except Exception as ex:
            print(f'[PedidoScreen] superTEF: {ex}')
            snack(self.page, 'Erro de comunicação com o superTEF', erro=True)
            return False
        finally:
            self._ocupado = False
            self.btn_lancar.disabled = False
            self.lbl_tef.visible = False
            self.content.update()

        if isinstance(resposta, payment_Response):
            if resposta.payment_status == 4:
                rec.CODIGO_AUTORIZACAO = f'{resposta.payment_data.nsu}|{resposta.payment_data.acquirer_cnpj}'
                rec.BANDEIRA = resposta.payment_data.brand
                rec.DATA_AUTORIZACAO = self._data_autorizacao_tef(resposta.payment_data.authorization_date_time)

            elif resposta.payment_status == 5:
                snack(self.page, 'Erro no pagamento ou pagamento cancelado na maquininha', erro=True)
                return False

        return True

    @staticmethod
    def _data_autorizacao_tef(valor) -> str:
        if valor is None:
            return '01/01/1901 00:00'

        data = utils.toDateTimeFormatZion(valor)

        if len(data) == 0:
            try:
                data = datetime.strftime(datetime.fromisoformat(valor.replace('Z', '+00:00')), '%d/%m/%Y %H:%M')
            except Exception:
                data = '01/01/1901 00:00'

        return data

    def _exclui_pagamento(self, id_pagamento: int):
        def _excluir():
            try:
                self.api.deleteItemPagamento(id_pagamento)
            except Exception as ex:
                snack(self.page, f'Não foi possível excluir o pagamento: {ex}', erro=True)
                return

            self._carrega_pagamento()

        confirmar(self.page, 'Excluir pagamento', 'O pagamento sai da conta desta mesa.', 'Excluir pagamento',
                  _excluir, perigo=True)

    def _fecha_mesa(self):
        if self._ocupado:
            return

        self._carrega_pagamento()

        if self.restante > 0.00:
            snack(self.page, 'Total de pagamento(s) insuficiente para fechar a mesa', erro=True)
            return

        numero = self.numero
        mesa = self.mesa.MESA
        nome_mesa = self.mesa.NOME_MESA
        emite_fiscal = bool(self.ck_fiscal.value)
        imprime = bool(self.ck_impressao.value)

        if imprime and not self.app.impressora:
            snack(self.page, 'Escolha a impressora no topo da tela', erro=True)
            return

        # Dados da comanda lidos ANTES de fechar (depois a mesa sai do salão).
        comanda = None

        if imprime:
            try:
                comanda = (self.api.getPedido(numero).ITEMS, self.api.getTotalPedido(numero),
                           self.api.listaPagamentos(numero))
            except Exception as ex:
                snack(self.page, f'Não foi possível montar a impressão do pedido: {ex}', erro=True)
                return

        try:
            # IMPRESSAO=False: a comanda sai daqui, na impressora escolhida,
            # e não pela fila do serviço de impressão (tb_fila_comanda).
            self.api.concluiPagamento(numero, False, 0)
        except Exception as ex:
            snack(self.page, f'Não foi possível fechar a mesa: {ex}', erro=True)
            return

        self._dirty = False
        self.app.mostra_salao()
        snack(self.page, f'Mesa {mesa} fechada')

        if comanda:
            self.app.imprime_comanda(mesa, nome_mesa, numero, *comanda)

        if emite_fiscal:
            self.app.emite_nfce_em_segundo_plano(numero, mesa)

    # ================================================================
    # aba Nota fiscal
    # ================================================================

    def _monta_fiscal(self) -> ft.Control:
        self.lista_nfe = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, expand=True)
        self.lbl_total_nfe = theme.display('R$ 0,00', size=22)
        self.txt_cpf = text_field('CPF / CNPJ na nota', width=260, max_length=18,
                                  hint_text='Deixe em branco para consumidor final',
                                  on_submit=lambda e: self._emite_nfce())

        self.btn_emitir = primary_button('Emitir NFC-e', icon=ft.icons.RECEIPT, on_click=lambda e: self._emite_nfce())
        self.btn_documento = ghost_button('Gerar documento', icon=ft.icons.QR_CODE,
                                          on_click=lambda e: self._gera_documento())

        self.ring_nfe = loading_ring()
        self.lbl_status_nfe = theme.body('', size=13, color=theme.INK_DIM, expand=True)
        self.icone_nfe = ft.Icon(ft.icons.CHECK_CIRCLE, color=theme.OK, size=20, visible=False)

        def _cab(t, w=None, expand=None, direita=False):
            return ft.Container(theme.label(t), width=w, expand=expand,
                                alignment=ft.alignment.center_right if direita else None)

        esquerda = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(controls=[_cab('Produto', expand=True), _cab('Qtde', 50, direita=True),
                                     _cab('Preço', 90, direita=True), _cab('Total', 100, direita=True),
                                     _cab('Tributo', 230)], spacing=theme.SPACE_SM),
                    self.lista_nfe,
                ],
                spacing=theme.SPACE_SM,
                expand=True,
            ),
            bgcolor=theme.SURFACE,
            border=ft.border.all(1, theme.BORDER),
            border_radius=theme.RADIUS_MD,
            padding=theme.SPACE_LG,
            expand=3,
        )

        direita = ft.Container(
            content=ft.Column(
                controls=[
                    theme.label('Total do pedido'),
                    self.lbl_total_nfe,
                    ft.Divider(color=theme.BORDER, height=theme.SPACE_LG),
                    self.txt_cpf,
                    ft.Row(controls=[self.btn_emitir, self.btn_documento], spacing=theme.SPACE_SM, wrap=True),
                    ft.Row(controls=[self.ring_nfe, self.icone_nfe, self.lbl_status_nfe], spacing=theme.SPACE_SM,
                           vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ],
                spacing=theme.SPACE_MD,
                expand=True,
            ),
            bgcolor=theme.SURFACE,
            border=ft.border.all(1, theme.BORDER),
            border_radius=theme.RADIUS_MD,
            padding=theme.SPACE_LG,
            expand=2,
        )

        return ft.Container(
            content=ft.Row(controls=[esquerda, direita], spacing=theme.SPACE_LG,
                           vertical_alignment=ft.CrossAxisAlignment.STRETCH, expand=True),
            padding=ft.padding.only(top=theme.SPACE_LG, bottom=theme.SPACE_LG),
            expand=True,
        )

    def _carrega_fiscal(self):
        self._set_loading(True)

        try:
            total = self.api.getTotalPedido(self.numero)
            fiscal = self.api.getFiscalCliente(self.numero)
            itens = self.api.listItensParaNFe(self.numero)
            tributos = self.app.tributos()
        except Exception as ex:
            self._set_loading(False)
            snack(self.page, f'Não foi possível carregar os dados da nota: {ex}', erro=True)
            return

        self.lbl_total_nfe.value = utils.currencyFormat(total.TOTAL_PEDIDO)
        self.txt_cpf.value = fiscal.CPF or ''

        opcoes = [ft.dropdown.Option(key=str(t.ID_TRIBUTO), text=t.NOME_OPERACAO) for t in tributos]

        def _linha(item):
            combo = dropdown('', list(opcoes), value=str(item.ID_TRIBUTO), width=230, dense=True)

            def _muda(e, n=item.NUMERO_ITEM, cb=combo):
                try:
                    self.api.setTributoItemPedido(n, int(cb.value))
                except Exception as ex:
                    snack(self.page, f'Não foi possível alterar o tributo: {ex}', erro=True)

            combo.on_change = _muda

            return ft.Row(
                controls=[
                    theme.body(item.DESCRICAO_PRODUTO, size=13, expand=True, max_lines=2,
                               overflow=ft.TextOverflow.ELLIPSIS),
                    theme.body(str(int(item.QTDE)), size=13, width=50, text_align=ft.TextAlign.RIGHT),
                    theme.body(utils.currencyFormat(item.PRECO), size=12, color=theme.INK_DIM, width=90,
                               text_align=ft.TextAlign.RIGHT),
                    theme.display(utils.currencyFormat(item.TOTAL), size=13, weight=ft.FontWeight.W_500, width=100,
                                  text_align=ft.TextAlign.RIGHT),
                    combo,
                ],
                spacing=theme.SPACE_SM,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )

        self.lista_nfe.controls = [_linha(i) for i in itens] or [
            theme.body('Nenhum item no pedido.', size=12, color=theme.INK_DIM)
        ]

        if not self.ring_nfe.visible:
            self.lbl_status_nfe.value = ''
            self.icone_nfe.visible = False

        self.content.update()
        self._set_loading(False)
        self.txt_cpf.focus()

    def _emite_nfce(self):
        if self._ocupado:
            return

        digitos = _so_digitos(self.txt_cpf.value)

        if digitos and len(digitos) not in (11, 14):
            snack(self.page, 'CPF / CNPJ inválido', erro=True)
            self.txt_cpf.focus()
            return

        if digitos:
            try:
                self.api.atualizaCpfNFCe(self.numero, digitos)
            except Exception as ex:
                snack(self.page, f'Não foi possível gravar o CPF/CNPJ: {ex}', erro=True)
                return

        self._ocupado = True
        self.btn_emitir.disabled = True
        self.ring_nfe.visible = True
        self.icone_nfe.visible = False
        self.lbl_status_nfe.value = 'Aguarde a emissão da NFC-e...'
        self.lbl_status_nfe.color = theme.INK_DIM
        self.content.update()

        tela = TelaZeus(self.page, self.app.prefs, self.lbl_status_nfe, self.icone_nfe)

        try:
            emite_nfce(tela, self.numero, self.app.impressora)
        except Exception as ex:
            msg = str(ex.args[0]) if ex.args else str(ex)
            snack(self.page, msg, erro=True)
            self.lbl_status_nfe.value = msg
        finally:
            # A mensagem final (autorizada/erro, escrita pelo Zeus em
            # lbl_status_nfe) fica na tela -- só some o indicador.
            self._ocupado = False
            self.btn_emitir.disabled = False
            self.ring_nfe.visible = False

            if tela.autorizada is False:
                self.lbl_status_nfe.color = theme.DANGER
            elif tela.autorizada:
                self.lbl_status_nfe.color = theme.OK

            try:
                self.content.update()
            except Exception:
                pass

    def _gera_documento(self):
        self.ring_nfe.visible = True
        self.ring_nfe.update()

        try:
            doc = self.api.getCupomFiscal(self.numero)
            # Mesmo comportamento de mesa.getCupomFiscal: o servidor devolve
            # o comando que abre o documento.
            os.system(doc)
        except Exception as ex:
            snack(self.page, f'Não foi possível gerar o documento: {ex}', erro=True)
        finally:
            self.ring_nfe.visible = False
            self.ring_nfe.update()

    # ================================================================
    # teclado
    # ================================================================

    def on_keyboard(self, e: ft.KeyboardEvent) -> bool:
        """Retorna True se tratou a tecla."""
        if e.key == 'Escape':
            self.voltar()
            return True

        if e.key == 'F2':
            self.tabs.selected_index = 0
            self.tabs.update()
            self._carrega_itens()
            return True

        if e.key == 'F3':
            if self._dirty:
                self._salva(silencioso=True)
            self.tabs.selected_index = 1
            self.tabs.update()
            self._carrega_pagamento()
            return True

        if e.key == 'F4':
            if self._dirty:
                self._salva(silencioso=True)
            self.tabs.selected_index = 2
            self.tabs.update()
            self._carrega_fiscal()
            return True

        return False


def _fmt(valor) -> str:
    try:
        v = round(float(valor), 2)
    except Exception:
        return '0'

    if v == int(v):
        return str(int(v))

    return f'{v:.2f}'.replace('.', ',')
