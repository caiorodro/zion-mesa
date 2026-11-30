import os
import time

import msvcrt


class TravaArquivo:
    """
    Trava de arquivo entre PROCESSOS (não só threads) — o app principal e o
    bot de faturamento (botFaturamento/) rodam como processos Python
    separados, e podem tentar ler+gravar o mesmo recurso local (número da
    próxima NF, fila de contingência) ao mesmo tempo. threading.Lock só
    protege dentro de um processo só; msvcrt.locking trava um arquivo em
    nível de sistema operacional, então funciona entre processos diferentes
    no Windows.

    Uso:
        with TravaArquivo(caminho):
            ... ler + gravar o recurso protegido ...
    """

    def __init__(self, caminho: str):
        self.caminho = caminho
        self._fh = None

    def __enter__(self):
        pasta = os.path.dirname(self.caminho)

        if pasta and not os.path.exists(pasta):
            os.makedirs(pasta, exist_ok=True)

        if not os.path.exists(self.caminho):
            open(self.caminho, 'a').close()

        self._fh = open(self.caminho, 'r+b')

        # LK_LOCK já tenta de novo internamente por um tempo, mas não é
        # garantido em todo Python/SO — insiste aqui até conseguir, sem
        # limite (as seções protegidas por essa trava são rápidas: só
        # ler+gravar um arquivo pequeno, nunca uma chamada de rede).
        while True:
            try:
                msvcrt.locking(self._fh.fileno(), msvcrt.LK_LOCK, 1)
                return self
            except OSError:
                time.sleep(0.1)

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            self._fh.seek(0)
            msvcrt.locking(self._fh.fileno(), msvcrt.LK_UNLCK, 1)
        finally:
            self._fh.close()
