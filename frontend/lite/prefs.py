"""Preferências locais do terminal -- o mesmo cfg/prefs.json e o mesmo
cfg/superTEF.json que views/mesa.py já lê/grava, pra app.py e appLite.py
poderem rodar na mesma máquina sem um desfazer o outro."""

import json
import os

from models.prefs import prefs
from superTEF.models.superTEF_Client import superTEF_Client

ARQ_PREFS = 'cfg/prefs.json'
ARQ_SUPERTEF = 'cfg/superTEF.json'


def carregaPrefs() -> prefs:
    padrao = prefs(
        IMPRESSAO_PEDIDO=False,
        IMPRESSAO_FISCAL=False,
        NUMERO_IMPRESSORA=0,
        PERCENTUAL_SERVICO=0,
        TEF=False,
    )

    if not os.path.exists(ARQ_PREFS):
        gravaPrefs(padrao)
        return padrao

    try:
        with open(ARQ_PREFS, 'r', encoding='utf-8') as fi:
            dados = json.loads(fi.read())
    except Exception as ex:
        print(f'[prefs] cfg/prefs.json ilegível, usando padrão: {ex}')
        return padrao

    base = dict(padrao.__dict__)
    base.update({k: v for k, v in dados.items() if k in base})

    return prefs(**base)


def gravaPrefs(p: prefs):
    with open(ARQ_PREFS, 'w', encoding='utf-8') as fi:
        fi.write(json.dumps(p.__dict__))


def carregaSuperTEF() -> superTEF_Client:
    if not os.path.exists(ARQ_SUPERTEF):
        with open(ARQ_SUPERTEF, 'w', encoding='utf-8') as fi:
            fi.write(json.dumps(superTEF_Client(cliente_chave='', pos_id=0, formasPagto=[]).__dict__))

    with open(ARQ_SUPERTEF, 'r', encoding='utf-8') as fi:
        return superTEF_Client(**json.loads(fi.read()))
