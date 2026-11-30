"""Tokens de design da interface lite do Zion Mesas -- mesma família
visual do Zion Delivery lite (fundo escuro de baixo brilho, um único
acento de ação), pra quem trabalha com os dois apps não estranhar.

A identidade própria do Mesas fica no "salão": cada mesa é um bloco
com o número grande e, nas mesas em consumo, uma barra embaixo que
mostra quanto da conta já foi pago. A cor da mesa diz o estado dela,
não decora.

Tema escuro por padrão, claro opcional pelo botão no cabeçalho (ver
lite/shell.py::MesaLite.alternarTema) -- mesmo esquema do PDV lite.
As cores abaixo começam como as do modo escuro e são sobrescritas por
aplicaModo() via globals().update(...); por isso o resto do app lê
theme.INK, theme.SURFACE etc. direto, na hora de montar o controle --
nunca guarde a cor num default de parâmetro (calculado 1x, travaria
no tom do startup) nem numa constante de módulo.
"""

import flet as ft

# -- paletas -------------------------------------------------------------

_ESCURO = {
    'BG': '#14161C',              # fundo da página
    'SURFACE': '#1C1F29',         # cards, painéis
    'SURFACE_RAISED': '#262A38',  # hover, diálogos, itens ativos
    'BORDER': '#30354A',          # bordas sutis
    'FIELD_BORDER': '#30354A',    # borda dos campos digitáveis

    'INK': '#E8E9EE',             # texto primário (branco suave, não #FFF puro)
    'INK_DIM': '#8B90A3',         # texto secundário / labels
    'INK_FAINT': '#5B6072',       # texto terciário / desabilitado

    'SIGNAL': '#FF7A45',          # único acento "ativo" -- ação primária
    'SIGNAL_SOFT': '#3A2A22',     # fundo suave do acento

    'OK': '#4E9A6F',              # pago / concluído / autorizado
    'WARN': '#D9A54B',            # atenção / parcial
    'DANGER': '#C9564F',          # erro / excluir / cancelar
    'INFO': '#5B8DEF',            # em andamento
}

_CLARO = {
    'BG': '#F3F4F8',              # fundo da página
    'SURFACE': '#FFFFFF',         # cards, painéis
    'SURFACE_RAISED': '#EBEEF6',  # hover, diálogos, itens ativos
    'BORDER': '#D8DBE6',          # bordas sutis
    'FIELD_BORDER': '#99A2C4',    # borda dos campos -- mais forte que BORDER,
                                  # senão some contra SURFACE_RAISED

    'INK': '#1D2236',             # texto primário (não #000 puro)
    'INK_DIM': '#565D7C',         # texto secundário / labels
    'INK_FAINT': '#8B91AC',       # texto terciário / desabilitado

    'SIGNAL': '#E2591F',          # mesmo acento, mais escuro pra manter
                                  # contraste sobre fundo claro
    'SIGNAL_SOFT': '#FBE2D2',     # fundo suave do acento

    'OK': '#2E8753',              # pago / concluído / autorizado
    'WARN': '#A6761B',            # atenção / parcial
    'DANGER': '#B8392F',          # erro / excluir / cancelar
    'INFO': '#2F6FDB',            # em andamento
}

# Estado da mesa -- a cor é o que está acontecendo na mesa. São apelidos
# das cores acima, recalculados em aplicaModo() junto com a paleta.
_ESTADOS_MESA = {
    'MESA_LIVRE': 'INK_FAINT',
    'MESA_RESERVADA': 'WARN',     # aberta com nome, ainda sem consumo lançado
    'MESA_CONSUMO': 'INFO',       # consumindo, nada pago
    'MESA_PARCIAL': 'WARN',       # parte da conta paga
    'MESA_PAGA': 'OK',            # conta toda paga, falta fechar
}

_PALETAS = {'escuro': _ESCURO, 'claro': _CLARO}

MODO_ATUAL = 'escuro'


def aplicaModo(modo: str):
    """Troca a paleta ativa. Não redesenha nada sozinho: quem chama
    reconstrói a árvore de controles (ver MesaLite.alternarTema)."""
    global MODO_ATUAL

    if modo not in _PALETAS:
        modo = 'escuro'

    paleta = _PALETAS[modo]
    globals().update(paleta)
    globals().update({k: paleta[v] for k, v in _ESTADOS_MESA.items()})
    MODO_ATUAL = modo


aplicaModo('escuro')

# -- tipografia ----------------------------------------------------------

FONT_DISPLAY = 'Space Grotesk'   # números de mesa, valores, títulos
FONT_BODY = 'Inter'              # UI, texto corrido

FONT_URLS = {
    FONT_DISPLAY: 'https://raw.githubusercontent.com/google/fonts/main/ofl/spacegrotesk/SpaceGrotesk%5Bwght%5D.ttf',
    FONT_BODY: 'https://raw.githubusercontent.com/google/fonts/main/ofl/inter/Inter%5Bopsz,wght%5D.ttf',
}

# -- espaçamento / forma ---------------------------------------------

SPACE_XS = 4
SPACE_SM = 8
SPACE_MD = 12
SPACE_LG = 16
SPACE_XL = 24

RADIUS_SM = 8
RADIUS_MD = 12
RADIUS_PILL = 999


def aplicaTema(page: ft.Page, modo: str = None):
    """Aplica a paleta/fontes à página. Chamado no startup do appLite.py
    e de novo (mesma page) toda vez que o tema é alternado."""
    aplicaModo(modo or MODO_ATUAL)

    page.fonts = dict(FONT_URLS)
    page.theme_mode = ft.ThemeMode.DARK if MODO_ATUAL == 'escuro' else ft.ThemeMode.LIGHT
    page.bgcolor = BG
    page.padding = 0

    page.theme = ft.Theme(font_family=FONT_BODY)
    page.dark_theme = ft.Theme(font_family=FONT_BODY)


def display(texto: str, size: int = 16, weight=ft.FontWeight.BOLD, color: str = None, **kwargs) -> ft.Text:
    # color=None (e não color=INK): default de parâmetro é calculado 1x e
    # travaria no tom do startup depois da troca de tema.
    return ft.Text(
        texto,
        font_family=FONT_DISPLAY,
        size=size,
        weight=weight,
        color=color or INK,
        **kwargs,
    )


def body(texto: str, size: int = 13, weight=ft.FontWeight.NORMAL, color: str = None, **kwargs) -> ft.Text:
    return ft.Text(
        texto,
        font_family=FONT_BODY,
        size=size,
        weight=weight,
        color=color or INK,
        **kwargs,
    )


def label(texto: str, color: str = None, **kwargs) -> ft.Text:
    """Rótulo pequeno, maiúsculo, espaçado -- usado acima de um campo,
    de um total ou de uma lista."""
    return ft.Text(
        texto.upper(),
        style=ft.TextStyle(
            font_family=FONT_BODY,
            size=11,
            weight=ft.FontWeight.W_600,
            color=color or INK_DIM,
            letter_spacing=0.6,
        ),
        **kwargs,
    )
