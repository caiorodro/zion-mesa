from typing import List

import win32ui
import win32con

from base.server import zionAPI
from base.utils import utils

from models.filtroCAIXA import filtroCAIXA
from models.resumoFechamento import resumoFechamento
from models.resumoOrigemFormaPagto import resumoOrigemFormaPagto
from models.somaPorOrigem import somaPorOrigem

class fechamentoPrint:
    # Resumo do fechamento de caixa impresso direto pelo terminal na
    # impressora escolhida na janela de fechamento -- mesmo layout do
    # Zion PDV (views/fechamentoPrint.py), mas com os dados vindos do
    # backend do Mesa (getResumoFechamento / getResumoFechamentoPorOrigem).
    def __init__(self, ID_CAIXA: int, impressora: str):
        self.api = zionAPI()

        self.ID_CAIXA = ID_CAIXA
        self.impressora = impressora
        self.utils = utils()

        self.dados: List[resumoFechamento] = []
        self.dadosOrigem: List[resumoOrigemFormaPagto] = []
        self.width = 30

        self.paint_func = self.paint_prn
        self.paint_func_dc_arg = None

    def getBackend(self, endpoint: str) -> list:
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}{endpoint}',
            filtroCAIXA(ID_CAIXA=self.ID_CAIXA).__dict__
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.api.url} está funcionando')

        if result.status_code != 200:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return result.json()

    async def getResumoFechamento(self):
        self.dados = [
            resumoFechamento(**item)
            for item in self.getBackend('getResumoFechamento')
        ]

    async def getResumoFechamentoPorOrigem(self):
        self.dadosOrigem = [
            resumoOrigemFormaPagto(**item)
            for item in self.getBackend('getResumoFechamentoPorOrigem')
        ]

    async def printFechamento(self):

        await self.getResumoFechamento()

        await self.getResumoFechamentoPorOrigem()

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

    def spaces(self, str1: str, spaces: int, _align: int) -> str:

        retorno = str1.strip().ljust(spaces) if _align == 0 else str1.strip().rjust(spaces)

        retorno = retorno.replace(" $", "R$")

        if len(retorno) > spaces:
            retorno = retorno[0 : spaces]

        return retorno

    def getContent(self) -> List[str]:

        if not self.dados:
            return [
                '',
                self.linhaPontilhada(),
                '        Resumo de Caixa',
                self.linhaPontilhada(),
                '',
                'Sem movimentação para resumir.',
                self.linhaPontilhada(),
            ]

        _content = [
            '',
            self.linhaPontilhada(),
            '        Resumo de Caixa',
            self.linhaPontilhada(),
            '',
            f'De  {self.dados[0].PERIODO_INICIAL}',
            f'Até {self.dados[0].PERIODO_FINAL}',
            '',
            f'Caixa: {self.dados[0].USUARIO}',
            '',
            'Resumo por forma de pagamento'
        ]

        for linha in self.dados:
            _content.append(
                self.linhaPontilhada()
            )

            _content.append(
                ''.join([
                    self.spaces(linha.FORMA_PAGTO, 15, 0),
                    self.spaces(self.utils.currencyFormat(linha.TOTAL), 15, 1)
                ])
            )

            if 'dinheiro' in linha.FORMA_PAGTO.lower():

                _content.append('')

                totalCalculado = round(
                    (linha.ABERTURA + linha.TOTAL + linha.REFORCO) - linha.SANGRIA,
                    2)

                _content.extend([
                    ''.join([
                        self.spaces('ABERTURA:', 15, 0),
                        self.spaces(self.utils.currencyFormat(linha.ABERTURA), 15, 1)
                    ]),

                    ''.join([
                        self.spaces('VALOR:', 15, 0),
                        self.spaces(self.utils.currencyFormat(linha.TOTAL), 15, 1)
                    ]),

                    ''.join([
                        self.spaces('SANGRIA:', 15, 0),
                        self.spaces(self.utils.currencyFormat(linha.SANGRIA), 15, 1)
                    ]),

                    ''.join([
                        self.spaces('REFORÇO:', 15, 0),
                        self.spaces(self.utils.currencyFormat(linha.REFORCO), 15, 1)
                    ]),

                    ''.join([
                        self.spaces('TOTAL:', 15, 0),
                        self.spaces(self.utils.currencyFormat(totalCalculado), 15, 1)
                    ]),

                    self.linhaPontilhada(),

                    ''.join([
                        self.spaces('FECH DINHEIRO:', 15, 0),
                        self.spaces(self.utils.currencyFormat(linha.VALOR_FECHAMENTO), 15, 1)
                    ]),

                    ''.join([
                        self.spaces('DIFERENÇA:', 15, 0),
                        self.spaces(self.utils.currencyFormat(linha.DIFERENCA), 15, 1)
                    ]),
                ])

        _content.append(
            self.linhaPontilhada()
        )

        _content.append(
            'Por Origem'
        )

        _content.append(
            self.linhaPontilhada()
        )

        origens = set(
            [item.ORIGEM for item in self.dadosOrigem]
            )

        sOrigem = [
            somaPorOrigem(
                ORIGEM=item,
                SOMA=sum(
                    [item1.TOTAL for item1 in self.dadosOrigem if item1.ORIGEM == item]
                )
            )
            for item in origens
        ]

        for item in sOrigem:
            _content.append(
                ''.join([
                    self.spaces(str(item.ORIGEM), 15, 0),
                    self.spaces(self.utils.currencyFormat(item.SOMA), 15, 1)
                ])
            )

        _content.append(
            self.linhaPontilhada()
        )

        somaOrigem = sum(
            [item.SOMA for item in sOrigem]
        )

        _content.append(
            ''.join([
                self.spaces('Total:', 15, 0),
                self.spaces(self.utils.currencyFormat(somaOrigem), 15, 1)
            ])
        )

        _content.append(
            self.linhaPontilhada()
        )

        _content.append(
            'Por Origem e Forma de Pagto'
        )

        _content.append(
            self.linhaPontilhada()
        )

        for item in self.dadosOrigem:
            _content.extend(
                [
                    str(item.ORIGEM),
                    ''.join([
                        self.spaces(item.FORMA_PAGTO, 15, 0),
                        self.spaces(self.utils.currencyFormat(item.TOTAL), 15, 1)
                    ])
                ]
            )

            _content.append(
                self.linhaPontilhada()
            )

        return _content

    def linhaPontilhada(self):
        return '-' * self.width
