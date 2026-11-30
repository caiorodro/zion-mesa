import os
from typing import List

import win32con
import win32ui
from PIL import ImageWin
import qrcode

from base.utils import utils
from models.dadosNFCe import dadosNFCe

utils = utils()


class danfeNFCePrint:
    """
    DANFE simplificado de NFC-e (texto + QR Code) impresso direto na
    impressora térmica configurada — as DLLs do Zeus/DFe.NET não têm nenhum
    gerador de PDF/DANFE, então esse recibo substitui o PDF que o ACBr gera.
    Segue o mesmo padrão de views/pedidoPrint.py (win32ui, MM_TWIPS).
    """

    def __init__(self, impressora: str, dados: List[dadosNFCe], chave: str,
                 protocolo: str, dataAutorizacao: str, qrCodeUrl: str,
                 contingencia: bool = False):
        self.impressora = impressora
        self.dados = dados
        self.chave = chave
        self.protocolo = protocolo
        self.dataAutorizacao = dataAutorizacao
        self.qrCodeUrl = qrCodeUrl
        # SEFAZ estava fora do ar na hora da emissão: sem protocolo/data de
        # autorização ainda (só existem quando a fila de contingência
        # conseguir retransmitir) — o recibo avisa isso em vez de mostrar
        # campos vazios como se fosse autorizada de verdade.
        self.contingencia = contingencia

        self.width = 32
        self.ladoQrTwips = 1800  # ~ 2,3cm em MM_TWIPS (1440 twips = 1 polegada)

        self.paint_func = self.paint_prn
        self.paint_func_dc_arg = None

    def linhaPontilhada(self) -> str:
        return '-' * self.width

    def spaces(self, str1: str, spaces: int, alinhaDireita: bool = False) -> str:
        texto = str1.strip()

        return texto.rjust(spaces) if alinhaDireita else texto.ljust(spaces)

    def formataChaveDuasLinhas(self, chave: str) -> List[str]:
        # Chave de acesso = 44 dígitos = 11 grupos de 4. Larga demais pra uma
        # linha só de 32 colunas (44 + 10 espaços = 54), então quebra em
        # duas: 6 grupos (29 col) + 5 grupos (24 col).
        chave = utils.onlyNumbers0(chave)
        grupos = [chave[i:i + 4] for i in range(0, len(chave), 4)]

        return [
            ' '.join(grupos[0:6]),
            ' '.join(grupos[6:11]),
        ]

    def getContent(self) -> List[str]:
        rec = self.dados[0]

        _content = [
            rec.NOME_EMITENTE,
            f'CNPJ: {utils.onlyNumbers0(rec.CNPJ_EMITENTE)}',
            f'{rec.ENDERECO_EMITENTE}, {rec.NUMERO_ENDERECO}',
            f'{rec.BAIRRO_EMITENTE} - {rec.CIDADE_EMITENTE}/{rec.UF_EMITENTE}',
            self.linhaPontilhada(),
            'DANFE NFC-e',
            'Documento Auxiliar da Nota Fiscal',
            'de Consumidor Eletrônica',
            self.linhaPontilhada(),
            'Produto  Qtde     Unit     Total',
            self.linhaPontilhada(),
        ]

        for item in self.dados:
            qtde = int(item.QTDE) if item.QTDE == int(item.QTDE) else item.QTDE

            _content.append(item.PRODUTO[0:self.width])
            _content.append(
                f'{self.spaces(str(qtde), 8, True)}'
                f'{self.spaces(utils.currencyFormat(item.PRECO), 10, True)}'
                f'{self.spaces(utils.currencyFormat(item.TOTAL), 14, True)}'
            )

        somaTotal = sum(item.TOTAL for item in self.dados)
        desconto = rec.DESCONTO or 0.0

        _content.extend([
            self.linhaPontilhada(),
            f'TOTAL: {utils.currencyFormat(somaTotal)}',
        ])

        # Sem isso, o recibo mostrava o total cheio (soma dos itens) sem
        # nunca refletir o desconto aplicado na finalização -- o cliente
        # não via o desconto em lugar nenhum no papel, mesmo ele já saindo
        # certo no XML autorizado (vDesc/vNF, ver _montaNFe/_getTotal em
        # nfceZeus.py). Só aparece quando > 0, mesmo padrão de
        # views/pedidoPrint.py (recibo não-fiscal).
        if desconto > 0:
            _content.append(f'DESCONTO: -{utils.currencyFormat(desconto)}')
            _content.append(f'A PAGAR: {utils.currencyFormat(somaTotal - desconto)}')

        for pagto in rec.FORMA_PAGTO:
            _content.append(f'{pagto.DESCRICAO}: {pagto.VALOR}')

        _content.extend([
            self.linhaPontilhada(),
            f'NFC-e n. {rec.NUMERO_NF} série {rec.SERIE_NF}',
        ])

        if self.contingencia:
            _content.extend([
                'EMITIDA EM CONTINGENCIA',
                'PENDENTE DE AUTORIZACAO',
                'Sera transmitida automaticamente',
                'assim que a SEFAZ voltar',
            ])
        else:
            _content.extend([
                f'{self.dataAutorizacao}',
                'Protocolo de autorização:',
                f'{self.protocolo}',
            ])

        _content.extend([
            self.linhaPontilhada(),
            'Chave de acesso:',
            *self.formataChaveDuasLinhas(self.chave),
            self.linhaPontilhada(),
            'Consulte pela Chave de Acesso em:',
            'www.nfce.fazenda.gov.br',
        ])

        return _content

    # -------------------------------------------------------------- desenho

    def paint_dc(self, dc, printer_dc, paint_each_string=True, centralizarNaPagina=False):
        scale_factor = 20

        x_y = 100, 150
        font_scale = 1
        y_direction_scale = 1

        if printer_dc:
            x_y = 100, 0
            font_scale = 10
            y_direction_scale = -1

        font0 = win32ui.CreateFont({
            "name": "Lucida Console",
            "height": scale_factor * font_scale,
            "weight": 400,
        })

        dc.SelectObject(font0)
        dc.SetBkColor(0x000000FF)
        dc.SetBkMode(win32con.TRANSPARENT)

        content = self.getContent()

        # Impressora térmica: papel estreito, faz sentido colar na margem
        # esquerda (x_y fixo acima). Impressora "de página" (PDF/A4, por
        # exemplo): a folha é bem maior que o recibo, então centraliza o
        # bloco inteiro (texto + QR) na página em vez de deixar tudo
        # colado no canto superior esquerdo.
        if centralizarNaPagina:
            x_y = self._centralizaConteudo(dc, content, scale_factor, font_scale)

        idx = 0

        for txt in content:
            dc.SelectObject(font0)
            dc.TextOut(x_y[0], x_y[1] + idx * scale_factor * font_scale * y_direction_scale, txt)
            idx += 1

        self._desenhaQrCode(dc, x_y, idx, scale_factor, font_scale, y_direction_scale)

    def _dimensoesPaginaTwips(self, dc) -> tuple:
        larguraMm = dc.GetDeviceCaps(win32con.HORZSIZE)
        alturaMm = dc.GetDeviceCaps(win32con.VERTSIZE)

        return (
            int(larguraMm / 25.4 * 1440),
            int(alturaMm / 25.4 * 1440),
        )

    def _centralizaConteudo(self, dc, content: List[str], scale_factor: int, font_scale: int) -> tuple:
        larguraLinha, _ = dc.GetTextExtent('X' * self.width)
        alturaLinha = scale_factor * font_scale
        alturaConteudo = len(content) * alturaLinha + self.ladoQrTwips

        larguraPagina, alturaPagina = self._dimensoesPaginaTwips(dc)

        xCentralizado = max(0, (larguraPagina - larguraLinha) // 2)
        # Só 1/4 do espaço sobrando vira margem superior (em vez de 1/2,
        # que centralizava de verdade) — sobe o início da impressão,
        # deixando mais respiro embaixo do que em cima.
        margemSuperior = max(0, (alturaPagina - alturaConteudo) // 4)

        # y negativo: nesse DC (MM_TWIPS, impressora) o eixo y cresce pra
        # cima, então descer a partir do topo da página é y negativo.
        return xCentralizado, -margemSuperior

    def _desenhaQrCode(self, dc, x_y, idx, scale_factor, font_scale, y_direction_scale):
        if not self.qrCodeUrl:
            return

        try:
            imagem = qrcode.make(self.qrCodeUrl).convert('RGB')
            dib = ImageWin.Dib(imagem)

            ladoTwips = self.ladoQrTwips
            yBase = x_y[1] + idx * scale_factor * font_scale * y_direction_scale

            # Centraliza em relação à largura real da linha de texto (medida
            # com a fonte já selecionada), não um valor fixo — assim
            # acompanha a largura de fato da área impressa.
            larguraLinha, _ = dc.GetTextExtent('X' * self.width)
            xCentralizado = x_y[0] + max(0, (larguraLinha - ladoTwips) // 2)

            box = (
                xCentralizado,
                yBase if y_direction_scale > 0 else yBase - ladoTwips,
                xCentralizado + ladoTwips,
                (yBase + ladoTwips) if y_direction_scale > 0 else yBase
            )

            dib.draw(dc.GetHandleOutput(), box)
        except Exception as ex:
            print(f'Erro ao desenhar o QR Code do DANFE: {ex}')

    def paint_wnd(self, wnd, paint_each_string=True):
        dc = wnd.GetWindowDC()
        self.paint_dc(dc, False, paint_each_string=paint_each_string)
        wnd.ReleaseDC(dc)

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

    def imprime(self, vias: int = 1):
        for _ in range(vias):
            self.paint_func(self.paint_func_dc_arg, paint_each_string=True)

    def salvaPDF(self, caminhoArquivo: str) -> str:
        # Usa a impressora virtual 'Microsoft Print to PDF' (nativa do
        # Windows) em vez de gerar o texto/QR numa lib de PDF à parte —
        # assim reaproveita exatamente o mesmo desenho (paint_dc /
        # getContent) da impressão térmica, então o layout do PDF fica
        # idêntico ao do cupom impresso na emissão. StartDoc com o segundo
        # argumento grava direto no arquivo, sem abrir a caixa "Salvar como".
        pasta = os.path.dirname(caminhoArquivo)

        if pasta and not os.path.exists(pasta):
            os.makedirs(pasta, exist_ok=True)

        dc = win32ui.CreateDC()
        dc.CreatePrinterDC('Microsoft Print to PDF')
        dc.SetMapMode(win32con.MM_TWIPS)
        dc.StartDoc('DANFE NFC-e', caminhoArquivo)
        dc.StartPage()
        self.paint_dc(dc, True, paint_each_string=True, centralizarNaPagina=True)
        dc.EndPage()
        dc.EndDoc()

        return caminhoArquivo
