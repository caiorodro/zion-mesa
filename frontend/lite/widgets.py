"""Peças visuais reaproveitáveis da interface lite. Não reaproveita
style/zControls.py (a biblioteca antiga): aqui tudo deriva da mesma
escala/paleta de lite/theme.py."""

import flet as ft

from lite import theme


def pill(texto: str, cor: str, cor_fundo: str = None) -> ft.Container:
    """Selo pequeno e arredondado -- estado da mesa, status."""
    return ft.Container(
        content=ft.Text(
            texto,
            font_family=theme.FONT_BODY,
            size=11,
            weight=ft.FontWeight.W_600,
            color=cor,
        ),
        bgcolor=cor_fundo or theme.SURFACE_RAISED,
        padding=ft.padding.symmetric(horizontal=8, vertical=3),
        border_radius=theme.RADIUS_PILL,
    )


def primary_button(texto: str, on_click=None, icon: str = None, expand=False, disabled=False, width=None) -> ft.ElevatedButton:
    return ft.ElevatedButton(
        text=texto,
        icon=icon,
        on_click=on_click,
        disabled=disabled,
        expand=expand,
        width=width,
        style=ft.ButtonStyle(
            bgcolor={ft.ControlState.DEFAULT: theme.SIGNAL, ft.ControlState.DISABLED: theme.SURFACE_RAISED},
            color={ft.ControlState.DEFAULT: '#1A1208', ft.ControlState.DISABLED: theme.INK_FAINT},
            icon_color={ft.ControlState.DEFAULT: '#1A1208', ft.ControlState.DISABLED: theme.INK_FAINT},
            text_style=ft.TextStyle(font_family=theme.FONT_BODY, weight=ft.FontWeight.W_600, size=13),
            shape=ft.RoundedRectangleBorder(radius=theme.RADIUS_SM),
            elevation=0,
            padding=ft.padding.symmetric(horizontal=16, vertical=14),
        ),
    )


def ghost_button(texto: str, on_click=None, icon: str = None, expand=False, cor: str = None, width=None, disabled=False) -> ft.OutlinedButton:
    return ft.OutlinedButton(
        text=texto,
        icon=icon,
        on_click=on_click,
        expand=expand,
        width=width,
        disabled=disabled,
        style=ft.ButtonStyle(
            color={ft.ControlState.DEFAULT: cor or theme.INK, ft.ControlState.DISABLED: theme.INK_FAINT},
            icon_color={ft.ControlState.DEFAULT: cor or theme.INK_DIM, ft.ControlState.DISABLED: theme.INK_FAINT},
            side=ft.BorderSide(1, theme.BORDER),
            text_style=ft.TextStyle(font_family=theme.FONT_BODY, weight=ft.FontWeight.W_500, size=13),
            shape=ft.RoundedRectangleBorder(radius=theme.RADIUS_SM),
            padding=ft.padding.symmetric(horizontal=14, vertical=14),
        ),
    )


def icon_button(icon: str, tooltip: str = '', on_click=None, cor: str = None, size: int = 18) -> ft.IconButton:
    return ft.IconButton(
        icon=icon,
        tooltip=tooltip,
        on_click=on_click,
        icon_color=cor or theme.INK_DIM,
        icon_size=size,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=theme.RADIUS_SM),
        ),
    )


def card(content: ft.Control, padding: int = theme.SPACE_LG, expand=None) -> ft.Container:
    return ft.Container(
        content=content,
        bgcolor=theme.SURFACE,
        border=ft.border.all(1, theme.BORDER),
        border_radius=theme.RADIUS_MD,
        padding=padding,
        expand=expand,
    )


def text_field(label_text: str, value='', password: bool = False, width=None, on_change=None,
               on_submit=None, expand=None, autofocus=False, max_length=None, multiline=False,
               prefix_icon=None, hint_text=None, on_blur=None, text_align=None, dense=False) -> ft.TextField:
    return ft.TextField(
        label=label_text,
        value='' if value is None else str(value),
        password=password,
        can_reveal_password=password,
        width=width,
        expand=expand,
        autofocus=autofocus,
        max_length=max_length,
        multiline=multiline,
        prefix_icon=prefix_icon,
        hint_text=hint_text,
        on_change=on_change,
        on_submit=on_submit,
        on_blur=on_blur,
        text_align=text_align or ft.TextAlign.LEFT,
        dense=dense,
        color=theme.INK,
        label_style=ft.TextStyle(color=theme.INK_DIM, font_family=theme.FONT_BODY),
        hint_style=ft.TextStyle(color=theme.INK_FAINT, font_family=theme.FONT_BODY),
        text_style=ft.TextStyle(color=theme.INK, font_family=theme.FONT_BODY),
        bgcolor=theme.SURFACE_RAISED,
        border_color=theme.FIELD_BORDER,
        focused_border_color=theme.SIGNAL,
        border_radius=theme.RADIUS_SM,
        cursor_color=theme.SIGNAL,
    )


def money_field(label_text: str, value=0, width=None, on_change=None, on_submit=None, expand=None) -> ft.TextField:
    """Campo de valor -- alinhado à direita, aceita vírgula ou ponto."""
    return text_field(
        label_text,
        value=_fmt_num(value),
        width=width,
        expand=expand,
        on_change=on_change,
        on_submit=on_submit,
        text_align=ft.TextAlign.RIGHT,
    )


def _fmt_num(value) -> str:
    if value in (None, ''):
        return ''

    try:
        v = float(value)
    except Exception:
        return str(value)

    if v == int(v):
        return str(int(v))

    return f'{v:.2f}'.replace('.', ',')


def dropdown(label_text: str, options: list, value=None, width=None, on_change=None, expand=None, dense=False) -> ft.Dropdown:
    return ft.Dropdown(
        label=label_text,
        options=options,
        value=value,
        width=width,
        expand=expand,
        dense=dense,
        on_change=on_change,
        color=theme.INK,
        label_style=ft.TextStyle(color=theme.INK_DIM, font_family=theme.FONT_BODY),
        text_style=ft.TextStyle(color=theme.INK, font_family=theme.FONT_BODY, size=13),
        bgcolor=theme.SURFACE_RAISED,
        fill_color=theme.SURFACE_RAISED,
        filled=True,
        border_color=theme.FIELD_BORDER,
        focused_border_color=theme.SIGNAL,
        border_radius=theme.RADIUS_SM,
    )


def checkbox(texto: str, value: bool = False, on_change=None) -> ft.Checkbox:
    return ft.Checkbox(
        label=texto,
        value=bool(value),
        on_change=on_change,
        active_color=theme.SIGNAL,
        check_color='#1A1208',
        label_style=ft.TextStyle(color=theme.INK, font_family=theme.FONT_BODY, size=13),
    )


def linha_valor(rotulo: str, valor: str, cor: str = None, destaque: bool = False) -> ft.Row:
    """Linha "rótulo .... valor" usada nos resumos de conta e de caixa."""
    return ft.Row(
        controls=[
            theme.body(rotulo, size=14 if destaque else 13, color=theme.INK if destaque else theme.INK_DIM,
                       weight=ft.FontWeight.W_600 if destaque else ft.FontWeight.NORMAL),
            ft.Container(expand=True),
            theme.display(valor, size=20 if destaque else 14, color=cor or theme.INK,
                          weight=ft.FontWeight.BOLD if destaque else ft.FontWeight.W_500),
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


def snack(page: ft.Page, texto: str, erro: bool = False):
    page.open(
        ft.SnackBar(
            content=ft.Text(texto, color=theme.INK, font_family=theme.FONT_BODY),
            bgcolor=theme.DANGER if erro else theme.SURFACE_RAISED,
            duration=4500 if erro else 2200,
        )
    )


def confirmar(page: ft.Page, titulo: str, texto: str, acao_texto: str, ao_confirmar, perigo: bool = False):
    """Diálogo de confirmação: o botão diz exatamente o que acontece."""

    def _sim(e):
        page.close(dlg)
        ao_confirmar()

    dlg = ft.AlertDialog(
        modal=True,
        bgcolor=theme.SURFACE_RAISED,
        title=theme.display(titulo, size=16),
        content=theme.body(texto, size=13, color=theme.INK_DIM),
        actions=[
            ft.TextButton('Voltar', on_click=lambda e: page.close(dlg),
                          style=ft.ButtonStyle(color=theme.INK_DIM)),
            ft.TextButton(acao_texto, on_click=_sim,
                          style=ft.ButtonStyle(color=theme.DANGER if perigo else theme.SIGNAL)),
        ],
    )

    page.open(dlg)


def loading_ring(visible: bool = False, size: int = 20) -> ft.ProgressRing:
    return ft.ProgressRing(color=theme.SIGNAL, width=size, height=size, stroke_width=2.5, visible=visible)
