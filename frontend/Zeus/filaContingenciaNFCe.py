import glob
import json
import os
import threading
import time
from datetime import datetime, timedelta

from Zeus.travaArquivo import TravaArquivo

# Mesmo padrão de fila local em disco de utils/filaPedidos.py, só que pra
# NFC-e emitidas em contingência (SEFAZ fora do ar) esperando retransmissão
# — uma por arquivo, processada por uma thread de fundo. O app principal e
# o bot de faturamento (botFaturamento/) são processos separados e os dois
# gravam/leem esses arquivos (o bot emite direto pra um pedido que já
# existe, então já grava com numeroPedido preenchido) — por isso a seção
# crítica de ler+modificar+gravar cada registro usa TravaArquivo (entre
# processos), não só o threading.Lock local (_lock protege só contra duas
# threads do MESMO processo colidirem, o que ainda pode acontecer dentro
# do app principal).
PASTA = os.path.join('Zeus', 'XMLs', 'contingencia')
_CAMINHO_LOCK = os.path.join(PASTA, '.trava.lock')

# Backoff exponencial entre tentativas de retransmissão: 60s, 120s, 240s...
# até um teto de 1h — não faz sentido bater na SEFAZ a cada 60s por horas
# se ela está fora do ar. Depois de muitas tentativas sem sucesso, avisa
# alto (em vez de tentar pra sempre em silêncio) que precisa de atenção
# manual — mas continua na fila, tentando; SEFAZ pode voltar a qualquer hora.
_BACKOFF_BASE_SEGUNDOS = 60
_BACKOFF_MAXIMO_SEGUNDOS = 3600
_TENTATIVAS_ALERTA = 10


class filaContingenciaNFCe:
    _thread_iniciada = False
    _lock = threading.Lock()

    @staticmethod
    def _caminho(numeroNF: int, serieNF) -> str:
        return os.path.join(PASTA, f'{serieNF}_{int(numeroNF):09d}.json')

    @staticmethod
    def salvar(numeroNF: int, serieNF, chave: str, dados: list,
               dhContIso: str, justificativa: str) -> str:
        os.makedirs(PASTA, exist_ok=True)

        registro = {
            'numeroNF': numeroNF,
            'serieNF': str(serieNF),
            'chave': chave,
            # dadosNFCe (List[dict], já serializável) usado pra remontar e
            # reassinar a mesma NFe na hora de reenviar (reenviaContingencia).
            'dados': dados,
            'dhCont': dhContIso,
            'justificativa': justificativa,
            # Preenchidos depois: numeroPedido assim que FilaPedidos salvar
            # o pedido de verdade (vinculaPedido); protocolo/dataAutorizacao/
            # xmlAutorizado quando a retransmissão autorizar.
            'numeroPedido': None,
            'protocolo': None,
            'dataAutorizacao': None,
            'xmlAutorizado': None,
            'tentativas': 0,
            'proximaTentativa': None,
        }

        caminho = filaContingenciaNFCe._caminho(numeroNF, serieNF)

        with TravaArquivo(_CAMINHO_LOCK):
            with open(caminho, 'w', encoding='utf-8') as fi:
                json.dump(registro, fi, ensure_ascii=False)

        return caminho

    @staticmethod
    def _listarArquivos() -> list:
        if not os.path.exists(PASTA):
            return []

        return sorted(glob.glob(os.path.join(PASTA, '*.json')))

    @staticmethod
    def vinculaPedido(numeroNF: int, serieNF, numeroPedido: int) -> None:
        # Chamado por utils/filaPedidos.py assim que o pedido em si é
        # salvo no backend e ganha um NUMERO_PEDIDO de verdade — pode
        # acontecer ANTES ou DEPOIS da retransmissão da NFC-e autorizar,
        # já que são duas filas/threads independentes.
        caminho = filaContingenciaNFCe._caminho(numeroNF, serieNF)

        with TravaArquivo(_CAMINHO_LOCK):
            if not os.path.exists(caminho):
                return

            with open(caminho, 'r', encoding='utf-8') as fi:
                registro = json.load(fi)

            registro['numeroPedido'] = numeroPedido

            if registro.get('protocolo'):
                # A retransmissão já tinha autorizado antes do pedido ser
                # gravado — não precisa mais esperar, finaliza agora.
                filaContingenciaNFCe._finaliza(registro)
                os.remove(caminho)
                return

            with open(caminho, 'w', encoding='utf-8') as fi:
                json.dump(registro, fi, ensure_ascii=False)

    @staticmethod
    def _finaliza(registro: dict) -> None:
        # Mesmo POST que o caminho normal (não-contingência) já usa —
        # PROCESSADO=10, só chamado agora que existe protocolo de verdade.
        try:
            from Zeus.models.notaAutorizada import notaAutorizada
            from api.server import zionAPI

            nota = notaAutorizada(
                NUMERO_NF=registro['numeroNF'],
                SERIE_NF=int(registro['serieNF']) if str(registro['serieNF']).isdigit() else 0,
                NUMERO_PEDIDO=registro['numeroPedido'],
                CHAVE_ACESSO=registro['chave'],
                PROTOCOLO_AUTORIZACAO=registro['protocolo'],
                XML_AUTORIZADO=registro['xmlAutorizado'],
            )

            api = zionAPI()
            api.makeRequest('post', f'{api.url}finalizaNFCe_V2', nota.__dict__)
        except Exception as ex:
            print(
                f'[filaContingenciaNFCe] Falha ao gravar NFC-e '
                f'{registro.get("numeroNF")} autorizada no backend: {ex}'
            )

    @staticmethod
    def _calculaBackoff(tentativas: int) -> int:
        return min(_BACKOFF_BASE_SEGUNDOS * (2 ** tentativas), _BACKOFF_MAXIMO_SEGUNDOS)

    @staticmethod
    def _registraFalhaComunicacao(caminho: str, registro: dict) -> None:
        tentativas = registro.get('tentativas', 0) + 1
        esperaSegundos = filaContingenciaNFCe._calculaBackoff(tentativas)

        registro['tentativas'] = tentativas
        registro['proximaTentativa'] = (
            datetime.now() + timedelta(seconds=esperaSegundos)
        ).isoformat()

        if tentativas == _TENTATIVAS_ALERTA:
            print(
                f'[filaContingenciaNFCe] ATENÇÃO: NF {registro["numeroNF"]}/'
                f'{registro["serieNF"]} já tentou retransmitir {tentativas} vezes '
                'sem sucesso — requer atenção manual (SEFAZ pode estar fora do '
                'ar há muito tempo, ou há um problema de rede persistente). '
                'Continua na fila, tentando a cada hora.'
            )

        with TravaArquivo(_CAMINHO_LOCK):
            with open(caminho, 'w', encoding='utf-8') as fi:
                json.dump(registro, fi, ensure_ascii=False)

    @staticmethod
    def processar() -> None:
        from Zeus.nfceZeus import NFCeZeus, ErroComunicacaoSefaz

        for caminho in filaContingenciaNFCe._listarArquivos():
            with TravaArquivo(_CAMINHO_LOCK):
                try:
                    with open(caminho, 'r', encoding='utf-8') as fi:
                        registro = json.load(fi)
                except Exception:
                    continue

            if registro.get('protocolo'):
                # Já autorizada, só falta o pedido ser salvo e chamar
                # vinculaPedido — nada a fazer aqui.
                continue

            proximaTentativa = registro.get('proximaTentativa')

            if proximaTentativa and datetime.now() < datetime.fromisoformat(proximaTentativa):
                # Ainda dentro da janela de backoff — não bate na SEFAZ de
                # novo antes da hora.
                continue

            engine = NFCeZeus(None, 0)

            try:
                resultado = engine.reenviaContingencia(registro)
            except ErroComunicacaoSefaz:
                # Ainda fora do ar — agenda a próxima tentativa com backoff
                # em vez de tentar de novo já no próximo ciclo.
                filaContingenciaNFCe._registraFalhaComunicacao(caminho, registro)
                continue
            except Exception as ex:
                print(f'[filaContingenciaNFCe] Falha ao reenviar {caminho}: {ex}')
                continue
            finally:
                del engine

            if resultado is None:
                # Rejeitada de verdade (não falha de comunicação) — tentar
                # nesse mesmo formato de novo não vai mudar o resultado.
                # Sai da fila; o XML enviado/retorno fica no log de
                # Zeus/XMLs/enviados pra alguém tratar manualmente.
                print(
                    f'[filaContingenciaNFCe] NF {registro["numeroNF"]}/'
                    f'{registro["serieNF"]} rejeitada ao retransmitir — '
                    'removida da fila de contingência, requer atenção manual.'
                )
                os.remove(caminho)
                continue

            with TravaArquivo(_CAMINHO_LOCK):
                registro['protocolo'] = resultado['protocolo']
                registro['dataAutorizacao'] = resultado['dataAutorizacao']
                registro['xmlAutorizado'] = resultado['xmlAutorizado']

                if registro.get('numeroPedido'):
                    filaContingenciaNFCe._finaliza(registro)
                    os.remove(caminho)
                else:
                    # Pedido ainda não foi salvo no backend (fila de
                    # pedidos roda à parte) — fica pendente só aguardando
                    # vinculaPedido, que finaliza quando isso acontecer.
                    with open(caminho, 'w', encoding='utf-8') as fi:
                        json.dump(registro, fi, ensure_ascii=False)

    @staticmethod
    def iniciarThreadDeEnvio(intervalo: int = 60) -> None:
        # Intervalo mais espaçado que FilaPedidos (15s): contingência é uma
        # situação de exceção (SEFAZ fora do ar), não vale a pena bater
        # tanto quanto a fila normal de pedidos.
        with filaContingenciaNFCe._lock:
            if filaContingenciaNFCe._thread_iniciada:
                return

            filaContingenciaNFCe._thread_iniciada = True

        def loop():
            while True:
                try:
                    filaContingenciaNFCe.processar()
                except Exception as ex:
                    print(f'[filaContingenciaNFCe] Erro no ciclo: {ex}')

                time.sleep(intervalo)

        threading.Thread(target=loop, daemon=True).start()
