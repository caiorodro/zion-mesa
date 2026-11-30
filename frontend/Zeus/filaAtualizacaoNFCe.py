"""
Fila offline pra reenviar ao backend a autorização de uma NFC-e que JÁ foi
autorizada pela SEFAZ de verdade (chave/protocolo reais), mas o POST
finalizaNFCe_V2 falhou bem na hora (backend fora do ar ou com erro nesse
instante específico) -- ver Zeus/nfceZeus.py:_atualizaBase() e
_persisteAutorizacao(). Sem isso, a nota fica autorizada mas o backend
nunca fica sabendo: tb_pedido_nfe não é atualizada, e uma consulta
posterior (getDadosNFCe) continua mostrando XML='' como se não tivesse
sido emitida -- mesmo a nota já valendo fiscalmente.

Diferente de Zeus/filaContingenciaNFCe.py (que reassina e reenvia a NF-e
pra SEFAZ): aqui a NF-e já está autorizada, só falta o POST pro backend
-- não precisa reconstruir XML nenhum, só reenviar o mesmo payload até o
backend confirmar. Mesmo espírito das filas offline de
Sangria/Reforço/Pedidos: grava localmente e uma thread de fundo reenvia
quando o backend voltar.
"""
import glob
import json
import os
import threading
import time

PASTA = os.path.join('Zeus', 'XMLs', 'atualizacoes_pendentes')


class filaAtualizacaoNFCe:
    _thread_iniciada = False
    _lock = threading.Lock()

    @staticmethod
    def salvar(nota: dict) -> str:
        os.makedirs(PASTA, exist_ok=True)

        with filaAtualizacaoNFCe._lock:
            numeroNF = nota.get('NUMERO_NF', 0)
            serieNF = nota.get('SERIE_NF', 0)
            nome = f"{serieNF}_{numeroNF}_{int(time.time() * 1000)}.json"
            caminho = os.path.join(PASTA, nome)

            with open(caminho, 'w', encoding='utf-8') as fi:
                json.dump(nota, fi, ensure_ascii=False)

        return caminho

    @staticmethod
    def _listarArquivos() -> list:
        if not os.path.exists(PASTA):
            return []

        return sorted(glob.glob(os.path.join(PASTA, '*.json')))

    @staticmethod
    def processar() -> None:
        from base.server import zionAPI

        if not zionAPI().makeConnectionTest():
            return

        api = zionAPI()

        for caminho in filaAtualizacaoNFCe._listarArquivos():
            try:
                with open(caminho, 'r', encoding='utf-8') as fi:
                    nota = json.load(fi)
            except Exception as ex:
                print(f'[filaAtualizacaoNFCe] Falha ao ler {caminho}: {ex}')
                continue

            try:
                result = api.makeRequest('post', f'{api.url}finalizaNFCe_V2', nota)

                if result is not None and result.status_code == 200:
                    os.remove(caminho)
                # Não confirmou (result None ou status != 200): fica na
                # fila, tenta de novo no próximo ciclo -- sem backoff (bem
                # mais raro que a fila de contingência da SEFAZ; o
                # intervalo normal de 15s já é folgado o bastante).
            except Exception as ex:
                print(f'[filaAtualizacaoNFCe] Falha ao reenviar {caminho}: {ex}')
                continue

    @staticmethod
    def iniciarThreadDeEnvio(intervalo: int = 15) -> None:
        with filaAtualizacaoNFCe._lock:
            if filaAtualizacaoNFCe._thread_iniciada:
                return

            filaAtualizacaoNFCe._thread_iniciada = True

        def loop():
            while True:
                try:
                    filaAtualizacaoNFCe.processar()
                except Exception as ex:
                    print(f'[filaAtualizacaoNFCe] Erro no ciclo: {ex}')

                time.sleep(intervalo)

        threading.Thread(target=loop, daemon=True).start()
