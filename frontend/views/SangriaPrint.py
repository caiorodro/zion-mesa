from datetime import datetime
from typing import List

import win32ui
import win32con

from base.server import zionAPI
from base.utils import utils

from models.filtroCAIXA import filtroCAIXA
from models.impressaoSangria import impressaoSangria

class SangriaPrint:
    # Sangrias do caixa impressas junto com o resumo do fechamento -- mesmo
    # layout do Zion PDV (views/SangriaPrint.py), com os dados vindos do
    # backend do Mesa (printSangria).
    def __init__(self, filtro: filtroCAIXA, impressora: str):
        self.api = zionAPI()
        self.utils = utils()

        self.width = 30

        self.paint_func = self.paint_prn
        self.paint_func_dc_arg = None

        self.impressora = impressora
        self.filtro = filtro
        self.items: List[impressaoSangria] = []

    def getSangrias(self) -> List[impressaoSangria]:
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}printSangria',
            self.filtro.__dict__
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.api.url} está funcionando')

        if result.status_code != 200:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return [impressaoSangria(**item) for item in result.json()]

    async def printSangria(self):
        self.items = self.getSangrias()

        # Sem sangria no caixa, não manda nada pra impressora (evita sair
        # uma página em branco depois do resumo).
        if not any(self.items):
            return

        self.paint_func(self.paint_func_dc_arg, paint_each_string=True)

    def paint_dc(self, dc, printer_dc, paint_each_string=True):
        scale_factor = 20

        x_y = 100, 150  # TopLeft from wnd's client area
        font_scale = 1
        y_direction_scale = 1
        y_ellipsis = 100

        if printer_dc:
            x_y = 100, 0  # TopLeft of the page. In order to move away from the point, X increases to positives, while Y to negatives
            font_scale = 10
            y_direction_scale = -1
            y_ellipsis = -100

        font0 = win32ui.CreateFont({
            "name": "Lucida Console",
            "height": scale_factor * font_scale,
            "weight": 400,
        })

        dc.SelectObject(font0)
        dc.SetBkColor(0x000000FF)
        dc.SetBkMode(win32con.TRANSPARENT)

        content = self.getContent()

        if not any(content):
            return

        if paint_each_string:
            for idx, txt in enumerate(content):
                dc.SelectObject(font0)
                dc.TextOut(x_y[0], x_y[1] + idx * scale_factor * font_scale * y_direction_scale, txt)
        else:
            dc.TextOut(*x_y, content)

        pen = win32ui.CreatePen(0, 0, 0)
        dc.SelectObject(pen)
        dc.Ellipse((50, y_ellipsis, *x_y))

    def paint_prn(self, printer_name, paint_each_string=True):

        printer_name = self.impressora
        dc = win32ui.CreateDC()
        dc.CreatePrinterDC(printer_name)
        dc.SetMapMode(win32con.MM_TWIPS)
        dc.StartDoc("Win32print")
        dc.StartPage()
        self.paint_dc(dc, True, paint_each_string=paint_each_string)
        dc.EndPage()
        dc.EndDoc()

    def spacesOnLimit(self, _str1, _width):
        l1 = _str1.split(' ')
        _linha = ""
        _linha1 = ""

        l2 = []

        for item in l1:
            _linha1 += item + " "

            if len(_linha1) > _width:
                l2.append(_linha.strip())
                _linha1 = item + " "
                _linha = ""

            _linha += item + " "

        l2.append(_linha.strip())

        return l2

    def getContent(self) -> List[str]:

        if not any(self.items):
            return []

        dt = datetime.strftime(
            datetime.now(),
            '%d/%m/%Y %H:%M'
        )

        caixaDe = self.items[0].CAIXA_DE

        _content = [
            '',
            f'Sangrias [{dt}]',
            f'Caixa de [{caixaDe}]',
            self.linhaPontilhada()
        ]

        for linha in self.items:

            descricao = self.spacesOnLimit(linha.DESCRICAO_CAIXA, self.width)

            _content.extend(
                [
                    '',
                    f'Data / Hora: {linha.DATA_SANGRIA}',
                    f'Usuário: {linha.USUARIO_CAIXA}'
                ]
            )

            _content.extend(descricao)

            _content.extend(
                [
                    f'Valor: {self.utils.currencyFormat(linha.VALOR_SANGRIA)}',
                    '',
                    '',
                    self.linhaPontilhada()
                ]
            )

        for i in range(6):
            _content.append('')

        return _content

    def linhaPontilhada(self):
        return '-' * self.width
