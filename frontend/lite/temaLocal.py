"""Lembra qual tema (claro/escuro) o operador escolheu nessa instalação --
arquivo próprio da lite (cfg/temaLite.json), não o cfg/prefs.json
compartilhado com o app.py (esse tem um dataclass com campos fixos em
models/prefs.py; um campo novo ali quebraria o dataclass)."""

import json
import os

_ARQUIVO = os.path.join('cfg', 'temaLite.json')


def ler() -> str:
    if not os.path.exists(_ARQUIVO):
        return 'escuro'

    try:
        with open(_ARQUIVO, 'r', encoding='utf-8') as fi:
            dados = json.load(fi)

        return dados.get('MODO', 'escuro')
    except Exception:
        return 'escuro'


def salvar(modo: str) -> None:
    pasta = os.path.dirname(_ARQUIVO)

    if pasta and not os.path.exists(pasta):
        os.makedirs(pasta, exist_ok=True)

    with open(_ARQUIVO, 'w', encoding='utf-8') as fi:
        json.dump({'MODO': modo}, fi)
