"""Salão -- a tela inicial do Zion Mesas lite.

Mesmas rotas e regras de views/mesa.py (listaMesas, abreNovaMesa,
abreConsumoMesa, cancelaAberturaMesa, imprimePreConta), num grid de
mesas que se ajusta à largura da janela em vez da tabela fixa de 4
colunas. Cada mesa mostra o estado pela cor e, quando em consumo, uma
barra de quanto da conta já foi pago.
"""

import threading

import flet as ft

from lite import theme
from lite.widgets import primary_button, ghost_button, icon_button, text_field, snack, confirmar, loading_ring, pill
from lite.pedido_screen import tempo_desde

from base.utils import utils
from models.listaDeMesa import listaDeMesa

# Mesmo salão de views/mesa.py::_mesaLayout (mesas 1 a 100).
MESAS_DO_SALAO = list(range(1, 101))

INTERVALO_REFRESH_SEG = 20

FILTROS = [('todas', 'Todas'), ('consumo', 'Em consumo'), ('livres', 'Livres')]


def _estado(item: listaDeMesa):
    """(rótulo, cor) -- mesmas faixas do badge de getCard_Pedido."""
    if item.NUMERO_PEDIDO == 0:
        return 'Reservada', theme.MESA_RESERVADA

    if item.TOTAL_PEDIDO <= 0.00 and item.TOTAL_PAGO <= 0.00:
        return 'Sem itens', theme.INK_DIM

    if item.TOTAL_PAGO <= 0.00:
        return 'Consumo', theme.MESA_CONSUMO

    if item.TOTAL_PAGO < item.TOTAL_PEDIDO:
        return 'Parcial', theme.MESA_PARCIAL

    return 'Pago', theme.MESA_PAGA


class MesasScreen:
    def __init__(self, page: ft.Page, app):
        self.page = page
        self.app = app
        self.api = app.api

        self.filtro = 'todas'
        self._lock = threading.Lock()
        self._parando = threading.Event()
        self._mesas = []

        self.txt_filtro = text_field('', hint_text='Nome da mesa ou nº do pedido  (Enter)', width=320,
                                     prefix_icon=ft.icons.SEARCH, dense=True,
                                     on_submit=lambda e: self.atualizar())
        self.btn_limpa = icon_button(ft.icons.CLOSE, 'Limpar busca', on_click=lambda e: self._limpa_busca())
        self.btn_limpa.visible = False
        self.txt_filtro.on_change = lambda e: self._mostra_limpa()

        self.chips = ft.Row(spacing=4)
        self.resumo = ft.Row(spacing=theme.SPACE_LG, vertical_alignment=ft.CrossAxisAlignment.CENTER)
        self.loading = loading_ring()

        self.grid = ft.GridView(
            expand=True,
            max_extent=210,
            child_aspect_ratio=0.86,
            spacing=theme.SPACE_MD,
            run_spacing=theme.SPACE_MD,
            padding=ft.padding.only(left=theme.SPACE_LG, right=theme.SPACE_LG, bottom=theme.SPACE_LG),
        )

        self.vazio = ft.Container(
            content=theme.body('', size=14, color=theme.INK_DIM),
            alignment=ft.alignment.center,
            expand=True,
            visible=False,
        )

        barra = ft.Container(
            content=ft.Row(
                controls=[
                    self.txt_filtro, self.btn_limpa,
                    ft.Container(width=theme.SPACE_SM),
                    self.chips,
                    self.loading,
                    ft.Container(expand=True),
                    self.resumo,
                ],
                spacing=theme.SPACE_SM,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.padding.symmetric(horizontal=theme.SPACE_LG, vertical=theme.SPACE_MD),
        )

        self.content = ft.Column(controls=[barra, self.grid, self.vazio], spacing=0, expand=True)

        self._desenha_chips({})

    # -- ciclo de atualização -----------------------------------------

    def iniciar(self):
        self.atualizar()
        threading.Thread(target=self._loop_refresh, daemon=True).start()

    def parar(self):
        self._parando.set()

    def _loop_refresh(self):
        # Outros terminais / o app do garçom abrem e lançam nas mesas --
        # atualiza sozinho, mas só com o salão na tela e sem diálogo aberto.
        while not self._parando.wait(INTERVALO_REFRESH_SEG):
            if not self.app.no_salao or self.app.dialogo_aberto():
                continue

            try:
                self.atualizar(mostraCarregando=False)
            except Exception as ex:
                print(f'[MesasScreen] falha ao atualizar: {ex}')

    def _mostra_limpa(self):
        tem = bool((self.txt_filtro.value or '').strip())

        if self.btn_limpa.visible != tem:
            self.btn_limpa.visible = tem
            self.btn_limpa.update()

    def _limpa_busca(self):
        self.txt_filtro.value = ''
        self.btn_limpa.visible = False
        self.txt_filtro.update()
        self.btn_limpa.update()
        self.atualizar()
        self.txt_filtro.focus()

    def focar_busca(self):
        try:
            self.txt_filtro.focus()
        except Exception:
            pass

    def atualizar(self, mostraCarregando: bool = True):
        if not self._lock.acquire(blocking=False):
            return

        try:
            if mostraCarregando:
                self.loading.visible = True
                self.loading.update()

            try:
                self._mesas = self.api.listaMesas(self.txt_filtro.value or '')
            except Exception as ex:
                if mostraCarregando:
                    snack(self.page, f'Não foi possível carregar as mesas: {ex}', erro=True)
                return
            finally:
                if mostraCarregando:
                    self.loading.visible = False
                    self.loading.update()

            self._desenha()
        finally:
            self._lock.release()

    # -- desenho -------------------------------------------------------

    def _desenha(self):
        ocupadas = {m.MESA: m for m in self._mesas}
        buscando = bool((self.txt_filtro.value or '').strip())

        livres = [n for n in MESAS_DO_SALAO if n not in ocupadas]
        numeros = sorted(set(MESAS_DO_SALAO) | set(ocupadas)) if not buscando else sorted(ocupadas)

        if self.filtro == 'consumo':
            numeros = [n for n in numeros if n in ocupadas]
        elif self.filtro == 'livres':
            numeros = [n for n in numeros if n not in ocupadas]

        self.grid.controls = [
            self._tile_ocupada(ocupadas[n]) if n in ocupadas else self._tile_livre(n)
            for n in numeros
        ]

        if not numeros:
            msg = 'Nenhuma mesa encontrada para essa busca.' if buscando else \
                ('Nenhuma mesa em consumo agora.' if self.filtro == 'consumo' else 'Nenhuma mesa livre agora.')
            self.vazio.content.value = msg

        self.vazio.visible = not numeros
        self.grid.visible = bool(numeros)

        em_aberto = sum(max(0.0, m.TOTAL_PEDIDO - m.TOTAL_PAGO) for m in self._mesas if m.NUMERO_PEDIDO > 0)

        contagem = {'todas': len(numeros) if self.filtro == 'todas' else None,
                    'consumo': len(self._mesas), 'livres': len(livres)}
        self._desenha_chips(contagem)

        self.resumo.controls = [
            self._kpi(str(len(self._mesas)), 'em consumo', theme.MESA_CONSUMO),
            self._kpi(str(len(livres)), 'livres', theme.INK_DIM),
            self._kpi(utils.currencyFormat(em_aberto), 'a receber', theme.INK),
        ]

        self.content.update()

    def _kpi(self, valor, rotulo, cor) -> ft.Row:
        return ft.Row(
            controls=[theme.display(valor, size=16, color=cor), theme.body(rotulo, size=12, color=theme.INK_DIM)],
            spacing=6,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def _desenha_chips(self, contagem: dict):
        def _chip(chave, texto):
            ativo = self.filtro == chave
            n = contagem.get(chave)

            return ft.Container(
                content=ft.Row(
                    controls=[
                        theme.body(texto, size=12, weight=ft.FontWeight.W_600,
                                   color=theme.INK if ativo else theme.INK_DIM),
                        theme.body(str(n), size=11, color=theme.INK_DIM) if n is not None and chave != 'todas' else ft.Container(),
                    ],
                    spacing=6,
                    tight=True,
                ),
                padding=ft.padding.symmetric(horizontal=12, vertical=7),
                bgcolor=theme.SURFACE_RAISED if ativo else None,
                border=ft.border.all(1, theme.BORDER if ativo else ft.colors.TRANSPARENT),
                border_radius=theme.RADIUS_PILL,
                on_click=lambda e, c=chave: self._muda_filtro(c),
                ink=True,
            )

        self.chips.controls = [_chip(c, t) for c, t in FILTROS]

    def _muda_filtro(self, chave):
        self.filtro = chave
        self._desenha()

    # -- mesas -----------------------------------------------------------

    def _numero(self, n, cor, size=30):
        return theme.display(str(n), size=size, color=cor, weight=ft.FontWeight.W_700)

    def _tile_livre(self, numero: int) -> ft.Container:
        acao = theme.body('Abrir mesa', size=12, color=theme.SIGNAL, weight=ft.FontWeight.W_600, opacity=0)

        def _hover(e):
            dentro = e.data == 'true'
            tile.border = ft.border.all(1, theme.SIGNAL if dentro else theme.BORDER)
            acao.opacity = 1 if dentro else 0
            tile.update()

        tile = ft.Container(
            content=ft.Column(
                controls=[
                    self._numero(numero, theme.INK_FAINT, size=34),
                    theme.body('Livre', size=12, color=theme.INK_FAINT),
                    acao,
                ],
                spacing=2,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            border=ft.border.all(1, theme.BORDER),
            border_radius=theme.RADIUS_MD,
            on_click=lambda e: self._abre_mesa_livre(numero),
            on_hover=_hover,
            tooltip=f'Abrir a mesa {numero}',
            animate=ft.animation.Animation(120, ft.AnimationCurve.EASE_OUT),
        )

        return tile

    def _tile_ocupada(self, m: listaDeMesa) -> ft.Container:
        rotulo, cor = _estado(m)
        nome = (m.NOME_MESA or '').strip() or 'Sem nome'

        if m.NUMERO_PEDIDO == 0:
            corpo = [
                ft.Container(expand=True),
                ft.Row(
                    controls=[
                        ghost_button('Cancelar', cor=theme.DANGER, expand=True,
                                     on_click=lambda e: self._cancela_abertura(m)),
                        primary_button('Abrir', expand=True, on_click=lambda e: self._abre_consumo(m.MESA)),
                    ],
                    spacing=6,
                ),
            ]
            ao_clicar = None
            subtitulo = 'Aberta sem consumo'
        else:
            itens = [str(i).strip() for i in (m.ITENS or []) if str(i).strip()]
            # Duas linhas no máximo -- o card tem altura fixa no grid.
            preview = itens[:2]

            if len(itens) > 2:
                preview = [itens[0], f'+ {len(itens) - 1} itens']

            pago = max(0.0, m.TOTAL_PAGO)
            fracao = min(1.0, pago / m.TOTAL_PEDIDO) if m.TOTAL_PEDIDO > 0 else 0.0

            acoes = [
                icon_button(ft.icons.PAYMENTS_OUTLINED, 'Pagamentos', on_click=lambda e: self.app.abre_pedido(m, 1)),
                icon_button(ft.icons.RECEIPT_LONG_OUTLINED, 'Imprimir pré-conta', on_click=lambda e: self._pre_conta(m)),
            ]

            # Mesmas regras de getCard_Pedido: sem itens/pagamentos só deixa
            # editar; nota fiscal só aparece com a conta toda paga.
            if m.TOTAL_PEDIDO <= 0.00 and m.TOTAL_PAGO <= 0.00:
                acoes = []
            elif m.TOTAL_PEDIDO > 0.00 and m.TOTAL_PAGO >= m.TOTAL_PEDIDO:
                acoes.append(icon_button(ft.icons.QR_CODE_2, 'Nota fiscal', cor=theme.OK,
                                         on_click=lambda e: self.app.abre_pedido(m, 2)))

            corpo = [
                ft.Column(
                    controls=[theme.body(f'· {t}', size=11, color=theme.INK_DIM, max_lines=1,
                                         overflow=ft.TextOverflow.ELLIPSIS) for t in preview]
                    or [theme.body('Nenhum item lançado', size=11, color=theme.INK_FAINT, italic=True)],
                    spacing=0,
                    expand=True,
                ),
                ft.Row(
                    controls=[
                        theme.display(utils.currencyFormat(m.TOTAL_PEDIDO), size=17),
                        ft.Container(expand=True),
                        theme.body(f'pago {utils.currencyFormat(pago)}', size=10, color=theme.INK_DIM) if pago > 0 else ft.Container(),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.END,
                ),
                ft.ProgressBar(value=fracao, color=cor, bgcolor=theme.SURFACE_RAISED, height=4, border_radius=2),
                ft.Row(controls=acoes, spacing=0, height=36, alignment=ft.MainAxisAlignment.END) if acoes
                else ft.Container(height=36, content=theme.body('Toque para lançar itens', size=11, color=theme.INK_FAINT),
                                  alignment=ft.alignment.center_left),
            ]
            ao_clicar = lambda e: self.app.abre_pedido(m, 0)
            tempo = tempo_desde(m.DATA_HORA)
            subtitulo = f'Pedido {m.NUMERO_PEDIDO}' + (f' · {tempo}' if tempo else '')

        def _hover(e):
            tile.bgcolor = theme.SURFACE_RAISED if e.data == 'true' else theme.SURFACE
            tile.update()

        # A faixa de cor à esquerda é um Container à parte: o Flutter não
        # aceita borda com lados diferentes junto com border_radius.
        tile = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Container(width=4, bgcolor=cor),
                    ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[self._numero(m.MESA, theme.INK), ft.Container(expand=True),
                                              pill(rotulo, cor, theme.BG)],
                                    vertical_alignment=ft.CrossAxisAlignment.START,
                                ),
                                theme.body(nome, size=13, weight=ft.FontWeight.W_600, max_lines=1,
                                           overflow=ft.TextOverflow.ELLIPSIS),
                                theme.body(subtitulo, size=11, color=theme.INK_FAINT, max_lines=1),
                                *corpo,
                            ],
                            spacing=4,
                        ),
                        padding=ft.padding.only(left=10, right=8, top=10, bottom=6),
                        expand=True,
                    ),
                ],
                spacing=0,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            bgcolor=theme.SURFACE,
            border=ft.border.all(1, theme.BORDER),
            border_radius=theme.RADIUS_MD,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            on_click=ao_clicar,
            on_hover=_hover if ao_clicar else None,
        )

        return tile

    # -- ações -----------------------------------------------------------

    def _abre_mesa_livre(self, numero: int):
        """Mesmo fluxo de abreJanelaMesaSelecionada + abreMesaSelecionada:
        abre a mesa com um nome e já entra no consumo dela."""
        if not self.app.caixa.exige_aberto():
            return

        txt_nome = text_field('Nome da mesa', hint_text='Opcional -- ex.: nome do cliente', max_length=30,
                              autofocus=True, width=320)

        def _abrir(e=None):
            try:
                self.api.abreNovaMesa(numero, (txt_nome.value or '').strip())
            except Exception as ex:
                snack(self.page, f'Não foi possível abrir a mesa {numero}: {ex}', erro=True)
                return

            self.page.close(dlg)
            self._abre_consumo(numero)

        txt_nome.on_submit = _abrir

        dlg = ft.AlertDialog(
            bgcolor=theme.SURFACE_RAISED,
            title=theme.display(f'Abrir mesa {numero}', size=18),
            content=ft.Container(txt_nome, width=320),
            actions=[
                ft.TextButton('Voltar', on_click=lambda e: self.page.close(dlg), style=ft.ButtonStyle(color=theme.INK_DIM)),
                primary_button(f'Abrir mesa {numero}', icon=ft.icons.TABLE_RESTAURANT, on_click=_abrir),
            ],
        )

        self.page.open(dlg)

    def _abre_consumo(self, numero: int):
        if not self.app.caixa.exige_aberto():
            return

        try:
            mesa = self.api.abreConsumoMesa(numero, self.app.caixa.id_caixa, self.app.prefs.PERCENTUAL_SERVICO)
        except Exception as ex:
            snack(self.page, f'Não foi possível abrir o consumo da mesa {numero}: {ex}', erro=True)
            self.atualizar()
            return

        self.app.abre_pedido(mesa, 0)

    def _cancela_abertura(self, m: listaDeMesa):
        def _cancelar():
            try:
                self.api.cancelaAberturaMesa(m.MESA)
            except Exception as ex:
                snack(self.page, f'Não foi possível cancelar a abertura: {ex}', erro=True)
                return

            snack(self.page, f'Abertura da mesa {m.MESA} cancelada')
            self.atualizar()

        confirmar(self.page, f'Cancelar a abertura da mesa {m.MESA}?',
                  'A mesa volta a ficar livre. Nada foi lançado nela ainda.',
                  'Cancelar abertura', _cancelar, perigo=True)

    def _pre_conta(self, m: listaDeMesa):
        if self.app.imprime_pre_conta(m.MESA, m.NOME_MESA, m.NUMERO_PEDIDO, m.VALOR_ADICIONAL, m.DESCONTO):
            snack(self.page, f'Pré-conta da mesa {m.MESA} impressa em {self.app.impressora}')
