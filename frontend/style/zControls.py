from typing import List
import flet as ft

from models.editPedido import editItemPedido
from models.filtroMesa import filtroMesa
from models.itemCaixa import itemCaixa
from models.itemTributo import itemTributo
from models.listaDeEmpresa import listaDeEmpresa
from models.listaDePagamentos import listaDePagamentos
from models.listaDeTributo import listaDeTributo
from models.nsu import nsu

from models.novaMesa import novaMesa

FIELD_HEIGHT_DEFAULT = 44

class zButton(ft.ElevatedButton):
    def __init__(self, text: str):
        super().__init__('')

        self.bgcolor = ft.colors.BLUE_600
        self.color = ft.colors.WHITE
        self.text = text

class zDarkButton(ft.ElevatedButton):
    def __init__(self, text: str):
        super().__init__('')

        self.bgcolor = '#2E3349'
        self.color = ft.colors.WHITE
        self.text = text

class zButtonDeleteItem(ft.DataCell):
    def __init__(self, act, dRow: ft.DataRow):
        super().__init__('')

        self.content = ft.Container(
            ft.IconButton( 
                bgcolor = ft.colors.WHITE70, 
                icon=ft.icons.DELETE_FOREVER_ROUNDED,
                icon_color=ft.colors.RED_800,
                tooltip='Deletar item da sacola',
                on_click=lambda e: act(dRow)),
            alignment=ft.alignment.center
        )

class checkBoxCell(ft.DataCell):
    def __init__(self, item: int):
        super().__init__('')

        cbID = ft.Checkbox(
            label=str(item),
            value=False
        )

        self.content = ft.Container(
            ft.Row([
                ft.Column(
                    controls=[cbID]
                )
            ]),
            alignment=ft.alignment.center_left
        )

class zButtonCell(ft.DataCell):
    def __init__(self, act, mesa: novaMesa):
        super().__init__('')

        nomeMesa = zTextInputCliente('Nome da mesa')
        nomeMesa.width = 180
        nomeMesa.max_length = 30

        btn = ft.ElevatedButton(
            text=f'Abrir\nMesa: {mesa.MESA}',
            bgcolor = ft.colors.BLUE_100,
            color = '#2E3349',
            height=50,
            width=130,
            on_click=lambda e: act(mesa, nomeMesa.value)
        )

        self.content = ft.Container(
            ft.Row([
                ft.Column(
                    controls=[nomeMesa]
                ),
                ft.Column(
                    controls=[btn]
                )
            ]),
            alignment=ft.alignment.center
        )

class zButtonDeletePagamento(ft.DataCell):
    def __init__(self, act, dRow: ft.DataRow):
        super().__init__('')

        self.content = ft.Container(
            ft.IconButton( 
                bgcolor = ft.colors.WHITE70, 
                icon=ft.icons.DELETE_FOREVER_ROUNDED,
                icon_color=ft.colors.RED_800,
                tooltip='Deletar Pagamento',
                on_click=lambda e: act(dRow)),
            alignment=ft.alignment.center
        )

class zButtonDeletePagamentoPedido(ft.DataCell):
    def __init__(self, act, ID_PAGAMENTO: int):
        super().__init__('')

        self.content = ft.Container(
            ft.IconButton( 
                bgcolor = ft.colors.WHITE70, 
                icon=ft.icons.DELETE_FOREVER_ROUNDED,
                icon_color=ft.colors.RED_800,
                tooltip='Deletar Pagamento',
                on_click=lambda e: act(ID_PAGAMENTO)),
            alignment=ft.alignment.center
        )

class zButtonEditCliente(ft.DataCell):
    def __init__(self, act, ID_CLIENTE: int):
        super().__init__('')

        self.content = ft.Container(
            ft.IconButton( 
                bgcolor = ft.colors.WHITE, 
                icon=ft.icons.EDIT,
                icon_color=ft.colors.BLUE_800,
                tooltip='Editar cliente',
                on_click=lambda e: act(ID_CLIENTE)),
            alignment=ft.alignment.center
        )

class zButtonEditEmpresa(ft.DataCell):
    def __init__(self, act, record: listaDeEmpresa):
        super().__init__('')

        self.content = ft.Container(
            ft.IconButton( 
                bgcolor = ft.colors.BLUE_800, 
                icon=ft.icons.EDIT,
                icon_color=ft.colors.WHITE,
                tooltip='Editar Merchant ID',
                on_click=lambda e: act(record)),
            alignment=ft.alignment.center
        )

class zIconButton(ft.IconButton):
    def __init__(self):
        super().__init__()

        self.bgcolor = ft.colors.BLUE_600
        self.icon_color = ft.colors.WHITE

class zButtonDeleteItemPedido(ft.DataCell):
    def __init__(self, item: editItemPedido, fn: any, idxRow: int):
        super().__init__('')

        self.content = ft.Container(
            ft.IconButton( 
                bgcolor = ft.colors.WHITE70, 
                icon=ft.icons.DELETE_FOREVER_ROUNDED,
                icon_color=ft.colors.RED_800,
                tooltip='Deletar Item',
                on_click=lambda e: fn(item, idxRow)
                ),
            alignment=ft.alignment.center
        )

class zLabel(ft.Text):
    def __init__(self, value: str):
        super().__init__()
        self.value = value
        self.font_family = "Roboto"
        self.color = ft.colors.WHITE
        self.style = ft.TextStyle(size=16)

class zLabelCard(ft.Text):
    def __init__(self, value: str):
        super().__init__()
        self.value = value
        self.font_family = "Roboto"
        self.color = ft.colors.BLUE_100,
        self.style = ft.TextStyle(size=16)

class zLabelPagamento(ft.Text):
    def __init__(self, value):
        super().__init__(value)

        self.bgcolor = ft.colors.TRANSPARENT
        self.color = '#2E3349'
        self.style = ft.TextStyle(size=16, weight=ft.FontWeight.BOLD)

class zLabelDelivery(ft.Text):
    def __init__(self, value):
        super().__init__(value)

        self.bgcolor = ft.colors.TRANSPARENT
        self.color = ft.colors.WHITE70
        self.style = ft.TextStyle(size=16)

class zLabelNFCe(ft.Text):
    def __init__(self, value):
        super().__init__(value)

        self.bgcolor = ft.colors.TRANSPARENT
        self.color = '#2E3349'
        self.style = ft.TextStyle(
            size=18,
            weight=ft.FontWeight.BOLD
            )

class zLabelTotaisCaixa(ft.Text):
    def __init__(self, value):
        super().__init__(value)

        self.bgcolor = ft.colors.TRANSPARENT
        self.color = '#2E3349'
        self.style = ft.TextStyle(weight=ft.FontWeight.BOLD, size=20)

class zLabelEditPedido(ft.Text):
    def __init__(self, value):
        super().__init__(value)

        self.bgcolor = ft.colors.TRANSPARENT
        self.color = '#2E3349'
        self.style = ft.TextStyle(weight=ft.FontWeight.BOLD, size=16)

class zTextPassword(ft.TextField):
    def __init__(self, text: str):
        super().__init__()
        self.label = text
        self.height = 34
        
        self.password = True
        self.bgcolor = ft.colors.BLUE_50
        self.color = ft.colors.BLACK
        self.border_color = ft.colors.BLACK87
        self.style = ft.TextStyle(size=14)
        self.label_style = ft.TextStyle(
            size=12,
            color=ft.colors.BLACK
        )

        self.focused_border_color = ft.colors.BLUE_600
        self.border_width = 1

        self.focused_bgcolor = ft.colors.WHITE
        self.focused_color = ft.colors.BLACK

class zInputTextNSUCell(ft.DataCell):
    def __init__(self, pgNsu: nsu, fn: any):
        super().__init__('')

        field = ft.TextField(
            value=pgNsu.NSU, 
            text_align=ft.alignment.center,
            bgcolor=ft.colors.WHITE,
            border_color = ft.colors.BLUE_300,
            color=ft.colors.BLACK,
            height=40
            )

        field.name=f'idPagamento_{pgNsu.ID_PAGAMENTO}'

        def gravaNSU(_control: any):
            idPagamento = int(
                _control.name.replace('idPagamento_', '')
                )

            fn(
                nsu(
                    ID_PAGAMENTO=idPagamento,
                    NSU=_control.value
                )
            )

        field.on_blur=lambda e: gravaNSU(e.control)

        self.content = ft.Container(
            field,
            alignment=ft.alignment.center,
            width=80
        )

class zButtonConferePagamento(ft.DataCell):
    def __init__(self, record: listaDePagamentos, fn: any):
        super().__init__("")

        _content = ft.IconButton(
            bgcolor=ft.colors.GREEN_400,
            icon=ft.icons.CHECK,
            icon_color=ft.colors.WHITE,
            tooltip="Conferir pagamento",
            hover_color=ft.colors.GREEN,
            focus_color=ft.colors.GREEN,
            on_click=lambda e: e.page.run_task(
                fn, record
            )
        )

        if record.VALOR_PAGO_STONE > 0.00:
            _content = ft.Text(
                'Conferido',
                style=ft.TextStyle(
                    size=16, font_family="Roboto", weight=ft.FontWeight.BOLD
                ),
                color=ft.colors.GREEN_900
            )

        self.content = ft.Container(
            content=_content,
            alignment=ft.alignment.center
        )

class zLabelConfig(ft.Text):
    def __init__(self, value):
        super().__init__(value)

        self.bgcolor = ft.colors.TRANSPARENT
        self.color = '#2E3349'
        self.style = ft.TextStyle(size=16)

class ztextInput(ft.TextField):
    def __init__(self, text: str):
        super().__init__()
        self.label = text
        self.height = 45
        self.color = ft.colors.WHITE60
        self.border_color = ft.colors.BLUE_300
        self.content_padding = 6
        self.style = ft.TextStyle(size=14)
        self.label_style = ft.TextStyle(size=12)

class zNumberInput(ft.TextField):
    def __init__(self, text: str):
        super().__init__()
        self.label = text
        self.height = 45
        self.color = ft.colors.BLACK
        self.border_color = ft.colors.BLACK
        self.style = ft.TextStyle(size=14)
        self.label_style = ft.TextStyle(size=12)
        self.keyboard_type = ft.KeyboardType.NUMBER
        self.focused_border_color = ft.colors.BLUE_600
        self.border_width = 1

class zValueInput(ft.TextField):
    def __init__(self, text: str):
        super().__init__()
        self.label = text
        self.height = 45
        self.bgcolor = '#2E3349'
        self.color = ft.colors.WHITE
        self.border_color = ft.colors.WHITE54
        self.style = ft.TextStyle(size=14)
        self.label_style = ft.TextStyle(size=12, color=ft.colors.WHITE54)
        self.width=165
        self.keyboard_type = ft.KeyboardType.NUMBER
        self.focused_border_color = ft.colors.BLUE_600
        self.border_width = 1

        self.focused_bgcolor = ft.colors.WHITE
        self.focused_color = ft.colors.BLACK

class zValueInputCliente(ft.TextField):
    def __init__(self, text: str):
        super().__init__()
        self.label = text
        self.height = 45
        self.bgcolor = ft.colors.BLUE_50
        self.color = ft.colors.BLACK
        self.border_color = ft.colors.BLACK87
        self.style = ft.TextStyle(size=14)
        self.label_style = ft.TextStyle(size=12, color=ft.colors.BLACK)

        self.keyboard_type = ft.KeyboardType.NUMBER
        self.focused_border_color = ft.colors.BLUE_600
        self.border_width = 1

        self.focused_bgcolor = ft.colors.WHITE
        self.focused_color = ft.colors.BLACK

class zTextInputPagamento(ft.TextField):
    def __init__(self, text: str):
        super().__init__()
        self.label = text
        self.height = 45

        self.bgcolor = ft.colors.BLUE_50
        self.color = ft.colors.BLACK
        self.border_color = ft.colors.BLACK87
        self.style = ft.TextStyle(size=14)
        self.label_style = ft.TextStyle(size=12, color=ft.colors.BLACK)

        self.focused_border_color = ft.colors.BLUE_600
        self.border_width = 1

        self.focused_bgcolor = ft.colors.WHITE
        self.focused_color = ft.colors.BLACK

class zTextInputDelivery(ft.TextField):
    def __init__(self, text: str):
        super().__init__()
        self.label = text
        self.height = 45

        self.bgcolor = '#2E3349'
        self.color = ft.colors.WHITE70
        self.border_color = ft.colors.WHITE54
        self.style = ft.TextStyle(size=14)
        self.label_style = ft.TextStyle(size=12, color=ft.colors.WHITE54)

        self.border_width = 1

class zTextInputCliente(ft.TextField):
    def __init__(self, text: str):
        super().__init__()
        self.label = text
        self.height = 45
        self.bgcolor = ft.colors.BLUE_50
        self.color = ft.colors.BLACK
        self.border_color = ft.colors.BLACK87
        self.style = ft.TextStyle(size=14)
        self.label_style = ft.TextStyle(size=12, color=ft.colors.BLACK)

        self.keyboard_type = ft.KeyboardType.NUMBER
        self.focused_border_color = ft.colors.BLUE_600
        self.border_width = 1

        self.focused_bgcolor = ft.colors.WHITE
        self.focused_color = ft.colors.BLACK

class zTextCell(ft.DataCell):
    def __init__(self, text: str, _width=None, _bgColor=None, _color=None, bold=False):
        super().__init__('')

        txt = ft.Text(
            text,
            style=ft.TextStyle(
                weight=ft.FontWeight.BOLD if bold else ft.FontWeight.NORMAL
            )
        )

        if isinstance(_width, int):
            txt.width = _width

        if isinstance(_bgColor, str) and 'cancelado' in text.lower():
            txt.bgcolor = _bgColor

        if isinstance(_color, str) and 'cancelado' in text.lower():
            txt.color = _color

        self.content = ft.Container(
            txt,
            alignment=ft.alignment.center_left
        )

class zTextCellHide(ft.DataCell):
    def __init__(self, text: str, _width=None):
        super().__init__('')

        txt = ft.Text(text)

        if isinstance(_width, int):
            txt.width = _width

        self.content = ft.Container(
            txt,
            alignment=ft.alignment.center_left
        )
        
        self.visible = False

class zValueCell(ft.DataCell):
    def __init__(self, text: str, bold: bool = None):
        super().__init__('')

        self.content = ft.Container(
            ft.Text(
                text,
                style=ft.TextStyle(
                    weight=ft.FontWeight.BOLD if bold else ft.FontWeight.NORMAL
                )
            ),
            alignment=ft.alignment.center_right
        )

class zValueDiffCell(ft.DataCell):
    def __init__(self, text: str):
        super().__init__('')

        tx = ft.Text(text)
        tx.color = ft.colors.RED
        tx.bgcolor = ft.colors.WHITE
        tx.style = ft.TextStyle(
            weight=ft.FontWeight.BOLD
        )

        self.content = ft.Container(
            tx,
            alignment=ft.alignment.center_right
        )

class zNumberCell(ft.DataCell):
    def __init__(self, text: str):
        super().__init__('')

        self.content = ft.Container(
            ft.Text(text),
            alignment=ft.alignment.center
        )

class zInputTextCell(ft.DataCell):
    def __init__(self, text: str):
        super().__init__('')

        field = ft.TextField(
            text, 
            text_align=ft.alignment.center,
            color=ft.colors.WHITE70,
            border_color = ft.colors.BLUE_300,
            height=40
            )

        self.content = ft.Container(
            field,
            alignment=ft.alignment.center,
            width=80,
            bgcolor='#2E3349'
        )

class zBanner(ft.Banner):
    def __init__(self, text: str, page: ft.Page):
        self.btnOk = ft.TextButton(text="Ok", on_click=lambda e: page.close(self))

        super().__init__(
            content=ft.Text(
                value=text,
                color=ft.colors.BLACK
            ),
            
            actions=[self.btnOk],

            bgcolor=ft.colors.BLUE_100,
            leading=ft.Icon(ft.icons.DONE, color=ft.colors.BLUE_ACCENT, size=20)
        )

class zAlert(ft.BottomSheet):
    def __init__(self, text: str, page: ft.Page):
        self.btnOk = ft.ElevatedButton("Ok", on_click=lambda _: page.close(self))

        super().__init__(
            content=ft.Container(
                padding=15,
                content=ft.Column(
                    tight=True,
                    controls=[
                        ft.Text(
                            text,
                            style=ft.TextStyle(
                                size=16,
                                font_family='Roboto',
                                weight=ft.FontWeight.BOLD
                            )),
                        self.btnOk
                    ],
                )
            )
        )

class zAlert_YesNo(ft.BottomSheet):
    def __init__(self, text: str, page: ft.Page, fnYes: any, recordItemPedido: any):

        def fn1():
            page.close(self)
            fnYes(recordItemPedido)

        self.btnYes = ft.ElevatedButton("Sim", on_click=lambda _: fn1())
        self.btnNo = ft.ElevatedButton("Não", on_click=lambda _: page.close(self))

        super().__init__(
            content=ft.Container(
                padding=15,
                content=ft.Row([
                    ft.Column(
                        controls=[
                            ft.Text(
                                text,
                                style=ft.TextStyle(
                                    size=16,
                                    font_family='Roboto',
                                    weight=ft.FontWeight.BOLD
                                ))
                        ]
                    ),
                    ft.Column(
                        controls=[self.btnYes]
                    ),
                    ft.Column(
                        controls=[self.btnNo]
                    )],
                    height=40,
                    width=480
                )
            )
        )

class zAlert_YesNo_Cancel_Abertura(ft.BottomSheet):
    def __init__(self, text: str, page: ft.Page, fnYes: any, filtro: filtroMesa):

        def fn1():
            page.close(self)
            fnYes(filtro)

        self.btnYes = ft.ElevatedButton("Sim", on_click=lambda _: fn1())
        self.btnNo = ft.ElevatedButton("Não", on_click=lambda _: page.close(self))

        super().__init__(
            content=ft.Container(
                padding=15,
                content=ft.Row([
                    ft.Column(
                        controls=[
                            ft.Text(
                                text,
                                style=ft.TextStyle(
                                    size=16,
                                    font_family='Roboto',
                                    weight=ft.FontWeight.BOLD
                                ))
                        ]
                    ),
                    ft.Column(
                        controls=[self.btnYes]
                    ),
                    ft.Column(
                        controls=[self.btnNo]
                    )],
                    height=40,
                    width=480
                )
            )
        )

class zAlert_YesNo_Async(ft.BottomSheet):
    def __init__(self, text: str, page: ft.Page, fnYes: any, recordItemPedido: any):

        def fn1():
            page.close(self)
            page.run_task(
                fnYes, recordItemPedido
            )

        self.btnYes = ft.ElevatedButton("Sim", on_click=lambda _: fn1())
        self.btnNo = ft.ElevatedButton("Não", on_click=lambda _: page.close(self))

        super().__init__(
            content=ft.Container(
                padding=15,
                content=ft.Row([
                    ft.Column(
                        controls=[
                            ft.Text(
                                text,
                                style=ft.TextStyle(
                                    size=16,
                                    font_family='Roboto',
                                    weight=ft.FontWeight.BOLD
                                ))
                        ]
                    ),
                    ft.Column(
                        controls=[self.btnYes]
                    ),
                    ft.Column(
                        controls=[self.btnNo]
                    )],
                    height=40,
                    width=480
                )
            )
        )

class zAlert_YesNo_Pagamento(ft.BottomSheet):
    def __init__(self, text: str, page: ft.Page, fnYes: any, ID_PAGAMENTO: int):

        def fn1():
            page.close(self)
            fnYes(ID_PAGAMENTO)

        self.btnYes = ft.ElevatedButton("Sim", on_click=lambda _: fn1())
        self.btnNo = ft.ElevatedButton("Não", on_click=lambda _: page.close(self))

        super().__init__(
            content=ft.Container(
                padding=15,
                content=ft.Row([
                    ft.Column(
                        controls=[
                            ft.Text(
                                text,
                                style=ft.TextStyle(
                                    size=16,
                                    font_family='Roboto',
                                    weight=ft.FontWeight.BOLD
                                ))
                        ]
                    ),
                    ft.Column(
                        controls=[self.btnYes]
                    ),
                    ft.Column(
                        controls=[self.btnNo]
                    )],
                    height=40,
                    width=480
                )
            )
        )

class zSuccess(ft.BottomSheet):
    def __init__(self, text: str, page: ft.Page):
        self.btnOk = ft.ElevatedButton("Ok", on_click=lambda _: page.close(self))

        super().__init__(
            content=ft.Container(
                padding=15,
                content=ft.Column(
                    tight=True,
                    controls=[
                        ft.Icon(
                            ft.icons.SUNNY
                        ),
                        ft.Text(
                            text,
                            style=ft.TextStyle(
                                size=16,
                                font_family='Roboto',
                                weight=ft.FontWeight.BOLD
                            )),
                        self.btnOk
                    ]
                )
            )
        )

class zButtonSelectCaixa(ft.DataCell):
    def __init__(self, item: itemCaixa, fn: any):
        super().__init__('')

        self.content = ft.Container(
            ft.IconButton( 
                bgcolor=ft.colors.WHITE60, 
                icon=ft.icons.CHECK_SHARP,
                icon_color=ft.colors.BLACK87,
                tooltip='Selecionar item',
                hover_color=ft.colors.BLUE_300,
                focus_color=ft.colors.BLUE_300,
                on_click=lambda e: fn(item)
            ),
            alignment=ft.alignment.center
        )

class zComboTributoCell(ft.DataCell):
    def __init__(self, lista: List[listaDeTributo], item: itemTributo, fn: any):
        super().__init__("")

        combo = ft.Dropdown(
            options=[],
            bgcolor="#2E3349",
            color=ft.colors.WHITE,
            width=200,
            border_width=4,
            focused_border_color=ft.colors.BLUE_600,
            focused_color=ft.colors.WHITE,
            on_change=lambda e: e.page.run_task(
                fn,
                itemTributo(
                    NUMERO_ITEM=item.NUMERO_ITEM,
                    ID_TRIBUTO=combo.value
                )
            )
        )

        combo.options = [
            ft.dropdown.Option(key=f"{item.ID_TRIBUTO}", text=f"{item.NOME_OPERACAO}") for item in lista
        ]

        combo.value = item.ID_TRIBUTO

        self.content = ft.Container(
            combo,
            alignment=ft.alignment.center_right
        )
