"""
Apaga toda pasta __pycache__ encontrada recursivamente a partir de uma
pasta raiz -- útil pra limpar cache de bytecode velho antes de empacotar
o app (PyInstaller) ou depois de mover/renomear módulos, quando o Python
às vezes continua importando um .pyc órfão em vez do .py atual.

Uso (da raiz do projeto):
    python utils/clean.py
    python utils/clean.py caminho/pra/outra/pasta
"""
import os
import shutil
import sys


def limpaPycache(pastaRaiz: str) -> list:
    """Percorre pastaRaiz recursivamente e apaga toda __pycache__
    encontrada. Devolve a lista de caminhos removidos."""
    removidas = []

    for pastaAtual, subpastas, _arquivos in os.walk(pastaRaiz):
        if '__pycache__' not in subpastas:
            continue

        caminho = os.path.join(pastaAtual, '__pycache__')

        try:
            shutil.rmtree(caminho)
            removidas.append(caminho)
        except Exception as ex:
            print(f'[clean] Falha ao remover {caminho}: {ex}')
            continue

        # __pycache__ nunca tem subpasta relevante pra descer -- tira da
        # lista que os.walk ainda vai visitar, já que acabou de ser apagada.
        subpastas.remove('__pycache__')

    return removidas


if __name__ == '__main__':
    pastaRaiz = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    print(f'Procurando __pycache__ a partir de: {pastaRaiz}')

    removidas = limpaPycache(pastaRaiz)

    if not removidas:
        print('Nenhuma pasta __pycache__ encontrada.')
    else:
        for caminho in removidas:
            print(f'Removida: {caminho}')

        print(f'\n{len(removidas)} pasta(s) __pycache__ removida(s).')
