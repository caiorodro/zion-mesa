"""Ponto de entrada da interface lite do Zion Mesas -- salão, consumo
da mesa, pagamento, NFC-e e caixa reconstruídos em Flet com visual
próprio (tema escuro por padrão, claro opcional via botão no cabeçalho
-- ver lite/theme.py e lite/shell.py::MesaLite.alternarTema), chamando os MESMOS endpoints/motores que
app.py/views/mesa.py e views/caixa.py já usam (ver lite/api.py).

app.py continua funcionando igual; os dois leem/gravam os mesmos
cfg/prefs.json, cfg/prefServer.json e cfg/superTEF.json.

Ficaram de fora só as telas que já não eram alcançáveis pelo app.py
atual (código sem botão que as abrisse em views/mesa.py): configuração
iFood/Zé Delivery, período de pedidos, finalizar/cancelar pedido e a
lista de "nova mesa".
"""

from datetime import datetime
import os
import ssl


def message(s: str):
    try:
        print(f'[{datetime.strftime(datetime.now(), "%d/%m/%Y %H:%M")}] {s}')
    except UnicodeEncodeError:
        pass


message('Aguarde! Iniciando o Zion Mesas (lite)...')

ssl._create_default_https_context = ssl._create_unverified_context

import flet as ft

from lite import theme, temaLocal
from lite.shell import MesaLite


def main(page: ft.Page):
    page.title = 'Zion Mesas'

    icon_path = os.path.join(os.getcwd(), 'img\\mesa_atendimento.ico')

    if os.path.exists(icon_path):
        page.window.icon = icon_path

    page.window.maximized = True
    theme.aplicaTema(page, modo=temaLocal.ler())

    # Fila de notas assinadas em contingência (SEFAZ fora do ar) e fila de
    # notas autorizadas cujo POST de persistência falhou -- mesmo padrão
    # de views/mesa.py::mesa.initControls.
    try:
        from Zeus.filaContingenciaNFCe import filaContingenciaNFCe
        filaContingenciaNFCe.iniciarThreadDeEnvio()

        from Zeus.filaAtualizacaoNFCe import filaAtualizacaoNFCe
        filaAtualizacaoNFCe.iniciarThreadDeEnvio()
    except Exception as ex:
        message(f'Filas de NFC-e não iniciadas: {ex}')

    app = MesaLite(page)

    page.add(app.content)
    page.update()

    app.iniciar()


ft.app(target=main)
