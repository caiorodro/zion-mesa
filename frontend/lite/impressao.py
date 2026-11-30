"""Impressão local da interface lite, sempre na impressora escolhida
pelo NOME (combo do salão, também nas abas de pagamento e no fechamento).

Por que local: no app atual, pré-conta, cozinha e a comanda do pedido
são impressas pelo serviço de impressão do Zion PDV (C#), que vigia
flags no banco (IMPRESSAO, IMPRESSAO_PRECONTA, tb_fila_comanda) e só
conhece "número de máquina" -- não dá pra mandar um nome de impressora
pra ele. Aqui o terminal imprime direto (mesmo jeito de
views/fechamentoPrint.py: texto em Lucida Console no DC da impressora)
e o backend só grava o efeito no banco sem acionar aquele serviço
(rotas registraPreConta / registraEnvioCozinha), pra não sair em dobro.

A escolha da impressora fica em cfg/impressoraLite.json -- não no
prefs.json, porque o app.py antigo quebra com chave nova lá.
"""

import json
import os
from datetime import datetime
from typing import List, Optional

from base.utils import utils

ARQ_IMPRESSORA = 'cfg/impressoraLite.json'
LARGURA = 32


# -- escolha da impressora -------------------------------------------

def listar_impressoras() -> List[str]:
    return utils.getPrinters()


def carrega_impressora() -> str:
    try:
        with open(ARQ_IMPRESSORA, 'r', encoding='utf-8') as fi:
            nome = (json.loads(fi.read()) or {}).get('IMPRESSORA') or ''
    except Exception:
        nome = ''

    if nome and nome in listar_impressoras():
        return nome

    return utils.getDefaultPrinter() or ''


def grava_impressora(nome: str):
    os.makedirs(os.path.dirname(ARQ_IMPRESSORA), exist_ok=True)

    with open(ARQ_IMPRESSORA, 'w', encoding='utf-8') as fi:
        fi.write(json.dumps({'IMPRESSORA': nome or ''}))


# -- saída -------------------------------------------------------------

def imprime_linhas(impressora: str, linhas: List[str], titulo: str = 'Zion Mesas', arquivo: Optional[str] = None):
    """Mesmo desenho de fechamentoPrint.paint_prn/paint_dc. `arquivo` só
    serve pra impressoras virtuais (ex.: Microsoft Print to PDF) gravarem
    direto num arquivo, sem abrir a janela de salvar."""
    if not impressora:
        raise Exception('Escolha a impressora no topo da tela do salão')

    import win32con
    import win32ui

    escala = 20
    fonte_escala = 10
    x, y = 100, 0

    dc = win32ui.CreateDC()
    dc.CreatePrinterDC(impressora)
    dc.SetMapMode(win32con.MM_TWIPS)
    if arquivo:
        dc.StartDoc(titulo, arquivo)
    else:
        dc.StartDoc(titulo)
    dc.StartPage()

    try:
        fonte = win32ui.CreateFont({'name': 'Lucida Console', 'height': escala * fonte_escala, 'weight': 400})
        dc.SelectObject(fonte)
        dc.SetBkMode(win32con.TRANSPARENT)

        for idx, txt in enumerate(linhas):
            dc.TextOut(x, y - idx * escala * fonte_escala, txt)
    finally:
        dc.EndPage()
        dc.EndDoc()


# -- formatação ----------------------------------------------------------

def _pontilhado() -> str:
    return '-' * LARGURA


def _centro(txt: str) -> str:
    return (txt or '')[:LARGURA].center(LARGURA).rstrip()


def _dois_lados(esq: str, dir: str) -> str:
    esq = (esq or '').rstrip()  # preserva o recuo das linhas de continuação
    dir = (dir or '').strip()
    espaco = LARGURA - len(dir) - 1

    return f'{esq[:espaco].ljust(espaco)} {dir}'


def _quebra(txt: str, largura: int) -> List[str]:
    palavras, linhas, atual = (txt or '').split(), [], ''

    for p in palavras:
        if len(atual) + len(p) + (1 if atual else 0) <= largura:
            atual = f'{atual} {p}' if atual else p
        else:
            if atual:
                linhas.append(atual)
            atual = p[:largura]

    if atual:
        linhas.append(atual)

    return linhas or ['']


def _moeda(v) -> str:
    return utils.currencyFormat(float(v or 0))


def _agora() -> str:
    return datetime.now().strftime('%d/%m/%Y %H:%M')


def _cabecalho(empresa: str, titulo: str, mesa: int, nome_mesa: str, numero_pedido: int) -> List[str]:
    linhas = []

    if empresa:
        linhas.append(_centro(empresa.upper()))

    linhas += [
        _pontilhado(),
        _centro(titulo),
        _pontilhado(),
        f'MESA {mesa}' + (f' - {nome_mesa.strip()}' if (nome_mesa or '').strip() else ''),
        f'Pedido {numero_pedido}',
        _agora(),
        _pontilhado(),
    ]

    return linhas


def _linhas_itens(itens) -> List[str]:
    """itens: objetos com QTDE, DESCRICAO_PRODUTO, TOTAL (editItemPedido)."""
    linhas = []

    for it in itens:
        prefixo = f'{it.QTDE}x '
        valor = _moeda(it.TOTAL)
        texto = _quebra(it.DESCRICAO_PRODUTO, LARGURA - len(prefixo))

        # Valor na mesma linha da última parte da descrição quando cabe.
        ultima = (prefixo if len(texto) == 1 else ' ' * len(prefixo)) + texto[-1]
        linhas += [(prefixo if i == 0 else ' ' * len(prefixo)) + t for i, t in enumerate(texto[:-1])]

        if len(ultima) + 1 + len(valor) <= LARGURA:
            linhas.append(_dois_lados(ultima, valor))
        else:
            linhas += [ultima, _dois_lados('', valor)]

    return linhas


def _linhas_totais(produtos, adicional, desconto, total) -> List[str]:
    linhas = [_pontilhado(), _dois_lados('PRODUTOS', _moeda(produtos))]

    if adicional:
        linhas.append(_dois_lados('ADICIONAL', _moeda(adicional)))
    if desconto:
        linhas.append(_dois_lados('DESCONTO', '-' + _moeda(desconto)))

    linhas += [_dois_lados('TOTAL', _moeda(total)), _pontilhado()]

    return linhas


# -- documentos ------------------------------------------------------

def linhas_pre_conta(empresa, mesa, nome_mesa, numero_pedido, itens, adicional, desconto) -> List[str]:
    produtos = round(sum(float(it.TOTAL or 0) for it in itens), 2)
    total = round(produtos + float(adicional or 0) - float(desconto or 0), 2)

    return (
        _cabecalho(empresa, 'PRE-CONTA', mesa, nome_mesa, numero_pedido)
        + _linhas_itens(itens)
        + _linhas_totais(produtos, adicional, desconto, total)
        + [_centro('NAO E DOCUMENTO FISCAL'), '', '', '']
    )


def linhas_cozinha(mesa, nome_mesa, numero_pedido, itens: List[tuple]) -> List[str]:
    """itens: [(qtde, descricao)]"""
    linhas = _cabecalho('', 'COZINHA', mesa, nome_mesa, numero_pedido)

    for qtde, descricao in itens:
        prefixo = f'{qtde}x '
        texto = _quebra(descricao, LARGURA - len(prefixo))
        linhas.append(prefixo + texto[0])
        linhas += [' ' * len(prefixo) + t for t in texto[1:]]
        linhas.append('')

    return linhas + [_pontilhado(), '', '', '']


def linhas_comanda(empresa, mesa, nome_mesa, numero_pedido, itens, total_pedido, pagamentos) -> List[str]:
    """Comanda do pedido ao fechar a mesa (o que o app atual manda pra
    tb_fila_comanda quando "Impressão" está marcado)."""
    produtos = float(total_pedido.TOTAL_PRODUTOS or 0)
    adicional = float(total_pedido.VALOR_ADICIONAL or 0)
    desconto = float(total_pedido.VALOR_DESCONTO or 0)
    total = round(produtos + adicional - desconto, 2)
    pago = round(sum(float(p.VALOR_PAGO or 0) for p in pagamentos), 2)

    linhas = (
        _cabecalho(empresa, 'PEDIDO', mesa, nome_mesa, numero_pedido)
        + _linhas_itens(itens)
        + _linhas_totais(produtos, adicional, desconto, total)
        + ['PAGAMENTOS']
        + [_dois_lados(p.DESCRICAO_FORMA, _moeda(p.VALOR_PAGO)) for p in pagamentos]
    )

    if pago > total:
        linhas.append(_dois_lados('TROCO', _moeda(pago - total)))

    return linhas + [_pontilhado(), _centro('NAO E DOCUMENTO FISCAL'), '', '', '']
