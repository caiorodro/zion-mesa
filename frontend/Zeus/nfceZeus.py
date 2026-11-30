import json
import os
import re
import sys
import threading
import time
from contextlib import contextmanager
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from base.server import zionAPI

from Zeus.models.configNFCe import configNFCe
from Zeus.models.notaAutorizada import notaAutorizada
from Zeus.travaArquivo import TravaArquivo
from models.dadosNFCe import dadosNFCe
from models.descontoItem import descontoItem
from models.FORMAS_PAGTO_IMPRESSAO import FORMAS_PAGTO_IMPRESSAO
from models.filtroMunicipio import filtroMunicipio
from models.filtroNFCe import filtroNFCe
from models.tPag import tPag

from base.utils import utils

# Dentro de um executável empacotado (PyInstaller), __file__ NÃO aponta pra
# uma pasta real em disco — pode resolver pra dentro do próprio .exe ou da
# pasta temporária de extração (sys._MEIPASS, que some ao fechar o app).
# Usar isso pra achar as DLLs do Zeus/DFe.NET faz o pythonnet não encontrar
# nada; e usar _MEIPASS pra gravar XML autorizado/numeração seria pior —
# perderia a numeração e a fila de contingência a cada reinício. Por isso,
# quando empacotado, a pasta Zeus/ é resolvida ao lado do .exe (precisa
# estar lá, copiada — é assim que já está em dist/Zeus/ hoje), igual
# cfg/ e json_temp/ já funcionam pro resto do app.
if getattr(sys, 'frozen', False):
    _ZEUS_DIR = os.path.join(os.path.dirname(sys.executable), 'Zeus')
else:
    _ZEUS_DIR = os.path.dirname(os.path.abspath(__file__))

_LIB_DIR = os.path.join(_ZEUS_DIR, 'lib')
_CONFIG_FILE = os.path.join(_ZEUS_DIR, 'configuracao.xml')

_lock = threading.Lock()
_dllsCarregadas = False

# Serializa, dentro do processo, toda conversa com a SEFAZ (envio,
# consulta, evento, inutilização) -- ver NFCeZeus._travaSefaz.
# ConfiguracaoServico.Instancia do Zeus é um singleton do processo: duas
# instâncias de NFCeZeus em threads diferentes (venda na tela + fila de
# contingência em segundo plano, ou NFC-e 65 + NF-e 55) reconfiguram o
# MESMO objeto (modelo, tpEmis...) e uma pode trocar a config no meio da
# chamada da outra. RLock porque um fluxo pode reentrar.
_lockSefaz = threading.RLock()
_ultimaChamadaSefaz = 0.0

# Respiro mínimo entre duas chamadas seguidas à SEFAZ no mesmo processo
# (rajada de notas do bot de faturamento, fila de contingência
# descarregando de uma vez) -- reduz o risco de bloqueio por consumo
# indevido (cStat 656). Curto de propósito: com a trava, a emissão já é
# uma de cada vez.
_INTERVALO_MINIMO_SEFAZ_SEG = 1.0


def _carregarDlls():
    # Carrega o runtime .NET Framework clássico (as DLLs do Zeus/DFe.NET são
    # .NET Framework 4.6.2, não .NET Core) e referencia as DLLs uma única vez
    # por processo.
    global _dllsCarregadas

    with _lock:
        if _dllsCarregadas:
            return

        import pythonnet
        pythonnet.load('netfx')

        import clr

        if _LIB_DIR not in sys.path:
            sys.path.append(_LIB_DIR)

        for nomeDll in (
            'DFe.Classes', 'DFe.Utils', 'DFe.Wsdl',
            'NFe.Classes', 'NFe.Utils', 'NFe.Wsdl', 'NFe.Servicos'
        ):
            clr.AddReference(nomeDll)

        _dllsCarregadas = True


def _dec(valor):
    # Os campos numéricos do DFe.NET são System.Decimal: o pythonnet não
    # converte float do Python pra Decimal automaticamente (só pra Double),
    # então todo valor monetário/quantidade precisa passar por aqui.
    from System import Decimal

    return Decimal(float(valor) if valor is not None else 0.0)


def _offsetBrasilia():
    # Horário de Brasília fixo (UTC-3) — o Brasil não tem mais horário de
    # verão desde 2019, então não varia ao longo do ano. Usado em vez de
    # deixar o .NET inferir o offset do fuso horário CONFIGURADO NO WINDOWS
    # da máquina que roda a emissão (System.DateTimeOffset(dtSemFuso) /
    # System.DateTimeOffset.Now): se esse PC estiver com o fuso do Windows
    # errado (ex.: veio configurado pra outro país), o dhEmi/dhCont sai com
    # o offset errado no XML e a SEFAZ rejeita a NFC-e por divergência de
    # data-hora, mesmo a nota tendo sido emitida na hora certa do Brasil.
    import System

    return System.TimeSpan.FromHours(-3)


class ErroComunicacaoSefaz(Exception):
    # Levantada quando a NFeAutorizacao/NfeConsultaProtocolo falha por não
    # conseguir falar com a SEFAZ (timeout, conexão recusada, DNS etc.) —
    # diferente de uma rejeição de negócio (nota com erro), que a própria
    # SEFAZ responde normalmente. É o gatilho pra emissão em contingência
    # (ver NFCeZeus._emiteContingencia).
    pass


class ProtocoloDivergente(Exception):
    # O protNFe devolvido pela SEFAZ não é o desta nota (chNFe e/ou digVal
    # diferentes da chave/assinatura do XML enviado). Já aconteceu em
    # produção (SEFAZ-MT, 10/2026): o retorno síncrono da autorização
    # trouxe o protocolo de uma nota de OUTRO emitente, recebida no mesmo
    # segundo -- e a nota era gravada como autorizada sem nunca ter
    # existido na SEFAZ (consulta pela chave: cStat 217).
    #
    # mesmaChave=True: o protocolo É desta chave, só o digVal não bate --
    # a SEFAZ tem autorizado um XML DIFERENTE com essa mesma chave.
    def __init__(self, mensagem: str, mesmaChave: bool = False):
        super().__init__(mensagem)
        self.mesmaChave = mesmaChave


class NFCeZeus:
    """
    Emissão de NFC-e usando o conjunto de bibliotecas Zeus (DFe.NET), via
    interop .NET (pythonnet). Interface pública equivalente à de NFCe
    (NFCe/emissaoNFCe.py, motor ACBrLib): emitirImprimirNFe / cancelarNFCe /
    codificarSenha — pra poder substituir NF_ACBr em views/caixa.py sem mudar
    os pontos de chamada.

    Escopo desta primeira versão: emissão de venda normal (autorização +
    tratamento de rejeição/duplicidade). Cancelamento, devolução, contingência
    e impressão de DANFE em PDF ainda não estão implementados aqui.
    """

    def __init__(self, telaCaixa: any, numeroPedido: int, modelo: int = 65):
        _carregarDlls()

        self.api = zionAPI()
        self.cx = telaCaixa
        self.numeroPedido = numeroPedido
        # 65 = NFC-e (cupom fiscal, o padrão até aqui), 55 = NF-e (venda
        # pra pessoa jurídica identificada, DANFE formal). Muda config de
        # serviço, identificação (ide), destinatário e numeração/arquivos
        # locais — o resto (emitente, produto, ICMS/PIS/COFINS, envio,
        # tratamento de retorno) é o mesmo motor pros dois modelos.
        self.modelo = modelo
        self.utils = utils()
        self._ultimaMensagem = ''

        # Callback opcional: def (texto: str) -> None. Quem chama pode
        # plugar aqui pra refletir o andamento da emissão em algum lugar
        # específico da tela (ex.: label do botão "Concluir Venda"), além
        # do que message() já faz por padrão.
        self.aoAtualizarStatus = None

        self.pagamentos = self._getCodigosPagamentos()
        self._configOperacional = self._lerConfigOperacional()
        self._configXml = self._lerConfiguracaoXml()

        self._cfgServico = self._montaConfiguracaoServico()
        self._certificado = self._carregaCertificado()

    # ------------------------------------------------------------ config

    def _getCodigosPagamentos(self) -> List[tPag]:
        with open(os.path.join(_ZEUS_DIR, 'cfg', 'codigoPagamento.txt'), 'r', encoding='utf-8') as fi:
            linhas = fi.read().split('\n')

        return [
            tPag(
                CODIGO=item.split(',')[0].strip(),
                DESCRICAO=item.split(',')[1].strip()
            )
            for item in linhas if ',' in item
        ]

    def _lerConfigOperacional(self) -> configNFCe:
        # Série da NFC-e e dados de PDV que não fazem parte do schema do
        # Zeus/DFe.NET (configuracao.xml) ficam nesse arquivo à parte.
        with open(os.path.join(_ZEUS_DIR, 'cfg', 'configNFCe.json'), 'r', encoding='utf-8') as fi:
            return configNFCe(**json.loads(fi.read()))

    def _lerConfiguracaoXml(self) -> dict:
        tree = ET.parse(_CONFIG_FILE)
        root = tree.getroot()

        def texto(caminho: str, default: str = '') -> str:
            el = root.find(caminho)
            return (el.text or default).strip() if el is not None and el.text else default

        return {
            'serialCertificado': texto('CfgServico/Certificado/Serial'),
            'timeOut': int(texto('CfgServico/TimeOut', '9000')),
            'cUF': int(texto('CfgServico/cUF', '23')),
            'tpAmb': texto('CfgServico/tpAmb', '2'),
            'diretorioSchemas': texto('CfgServico/DiretorioSchemas'),
            'diretorioSalvarXml': texto('CfgServico/DiretorioSalvarXml'),
            'validarCertificadoServidor': texto('CfgServico/ValidarCertificadoDoServidor', 'false') == 'true',
            'cIdToken': texto('ConfiguracaoCsc/CIdToken'),
            'csc': texto('ConfiguracaoCsc/Csc'),
            'emitCNPJ': texto('Emitente/CNPJ'),
            'emitXNome': texto('Emitente/xNome'),
            'emitXFant': texto('Emitente/xFant'),
            'emitIE': texto('Emitente/IE'),
            'emitCRT': texto('Emitente/CRT', '1'),
            'enderXLgr': texto('EnderecoEmitente/xLgr'),
            'enderNro': texto('EnderecoEmitente/nro'),
            'enderXBairro': texto('EnderecoEmitente/xBairro'),
            'enderCMun': texto('EnderecoEmitente/cMun'),
            'enderXMun': texto('EnderecoEmitente/xMun'),
            'enderUF': texto('EnderecoEmitente/UF'),
            'enderCEP': texto('EnderecoEmitente/CEP'),
            'enderFone': texto('EnderecoEmitente/fone'),
        }

    def _montaConfiguracaoServico(self):
        from NFe.Utils import ConfiguracaoServico
        from DFe.Classes.Flags import TipoAmbiente, ModeloDocumento, VersaoServico
        from NFe.Classes.Informacoes.Identificacao.Tipos import TipoEmissao
        from DFe.Classes.Entidades import Estado
        from DFe.Utils import TipoCertificado
        from System.Net import SecurityProtocolType

        cfg = ConfiguracaoServico.Instancia
        cfg.tpAmb = TipoAmbiente.Producao if self._configXml['tpAmb'] == '1' else TipoAmbiente.Homologacao
        cfg.tpEmis = TipoEmissao.teNormal
        cfg.cUF = Estado(self._configXml['cUF'])
        cfg.ModeloDocumento = ModeloDocumento.NFe if self.modelo == 55 else ModeloDocumento.NFCe
        cfg.VersaoLayout = VersaoServico.Versao400
        cfg.TimeOut = self._configXml['timeOut']
        cfg.DiretorioSchemas = self._configXml['diretorioSchemas']
        cfg.DiretorioSalvarXml = self._configXml['diretorioSalvarXml']
        cfg.SalvarXmlServicos = True
        cfg.ValidarCertificadoDoServidor = self._configXml['validarCertificadoServidor']

        # A SEFAZ hoje exige TLS 1.2; o valor do configuracao.xml ("Ssl3
        # Tls") e o default do .NET Framework nessa máquina (confirmei:
        # ServicePointManager.SecurityProtocol = Ssl3, Tls) são recusados
        # pelo servidor, derrubando a conexão ("A conexão subjacente estava
        # fechada"). Força TLS 1.2 aqui, igual o app de referência da Zeus
        # já fazia antes de qualquer envio.
        cfg.ProtocoloDeSeguranca = SecurityProtocolType.Tls12

        # Além do X509Certificate2 usado em .Assina() (_carregaCertificado),
        # os métodos de evento (cancelamento etc.) e a própria conexão com a
        # SEFAZ dependem do certificado configurado aqui. O certificado real
        # está no repositório do Windows (CurrentUser\My), não em arquivo.
        cfg.Certificado.TipoCertificado = TipoCertificado.A1Repositorio
        cfg.Certificado.Serial = self._configXml['serialCertificado']

        if cfg.DiretorioSalvarXml and not os.path.exists(cfg.DiretorioSalvarXml):
            os.makedirs(cfg.DiretorioSalvarXml, exist_ok=True)

        return cfg

    def _carregaCertificado(self):
        # Certificado real fica no repositório do Windows (CurrentUser\My),
        # não em arquivo .pfx — localizado pelo SerialNumber configurado em
        # Zeus/configuracao.xml (CfgServico/Certificado/Serial). Confirmado
        # invocando DFe.Utils.Assinatura.CertificadoDigital.ObterDoRepositorio
        # diretamente: essa é a mesma busca que ServicosNFe faz por dentro —
        # é por SerialNumber, não por Thumbprint (nome do campo engana).
        from System.Security.Cryptography.X509Certificates import (
            X509Store, StoreLocation, StoreName, X509FindType, OpenFlags
        )

        serial = self._configXml['serialCertificado']

        if not serial:
            raise Exception('Serial do certificado não configurado em Zeus/configuracao.xml')

        store = X509Store(StoreName.My, StoreLocation.CurrentUser)

        try:
            store.Open(OpenFlags.ReadOnly)

            encontrados = store.Certificates.Find(
                X509FindType.FindBySerialNumber, serial, False
            )

            if encontrados.Count == 0:
                raise Exception(
                    f'Certificado com SerialNumber {serial} não encontrado '
                    'no repositório do Windows (CurrentUser\\My).'
                )

            return encontrados[0]
        finally:
            store.Close()

    @contextmanager
    def _travaSefaz(self):
        # Toda chamada à SEFAZ passa por aqui (ver _lockSefaz): uma de cada
        # vez por processo, com um respiro mínimo entre elas, e reaplicando
        # a config DESTA instância no singleton do Zeus dentro da trava --
        # outra instância (outra thread) pode tê-lo reconfigurado depois do
        # __init__ desta.
        global _ultimaChamadaSefaz

        with _lockSefaz:
            espera = _INTERVALO_MINIMO_SEFAZ_SEG - (time.monotonic() - _ultimaChamadaSefaz)

            if espera > 0:
                time.sleep(espera)

            self._cfgServico = self._montaConfiguracaoServico()

            try:
                yield
            finally:
                _ultimaChamadaSefaz = time.monotonic()

    def message(self, str1: str):
        # Guardado pra quem chamou emitirAntesDaFila poder mostrar o motivo
        # de verdade num showAlert — sem isso, uma falha só aparecia no
        # console (que não é visível na tela do PDV).
        self._ultimaMensagem = str1

        if self.aoAtualizarStatus:
            try:
                self.aoAtualizarStatus(str1)
            except Exception:
                pass

        try:
            self.cx.objHistorico.lbl_Status_NFCe.value = str1
            self.cx.objHistorico.lbl_Status_NFCe.update()
        except Exception:
            print(f'[{datetime.strftime(datetime.now(), "%d/%m/%Y %H:%M:%S")}] {str1}')

    # ------------------------------------------------------------- dados

    def getDadosNFCe(self, numeroPedido: int) -> List[dadosNFCe]:
        result = self.api.makeRequest(
            "get",
            f"{self.api.url}getNFCe",
            filtroNFCe(
                NUMERO_PEDIDO=numeroPedido,
                SERIE_NF=self._configOperacional.SERIE_NFCE
            ).__dict__
        )

        if result is None:
            self.cx.showAlert(
                f"Erro interno. Verifique se o servidor {self.api.url} está funcionando"
            )
            return []

        if result.status_code != 200:
            self.cx.showAlert(
                f"Erro interno. Entre em contato com o suporte da Zion\n{result.text}"
            )
            return []

        dados = result.json()
        retorno = [dadosNFCe(**item) for item in dados]

        for item in retorno:
            item.FORMA_PAGTO = [FORMAS_PAGTO_IMPRESSAO(**item1) for item1 in item.FORMA_PAGTO]

        self._corrigeFusoServidorCloud(retorno, result)

        return retorno

    def _corrigeFusoServidorCloud(self, dados: List[dadosNFCe], result) -> None:
        """
        REMENDO TEMPORÁRIO -- REMOVER quando o fix do backend for deployado.

        getNFCe() no backend (views/pedido.py) monta DATA_HORA com
        datetime.now() em vez de pedido.DATA_HORA. Num backend na nuvem
        (Hostinger, EUA), isso carimba a hora ATUAL DO SERVIDOR (hoje,
        ~3h à frente do Brasil), não a hora real da venda -- e a SEFAZ
        rejeita a NFC-e por causa disso (dhEmi não bate com o horário real
        -- ver rejeição 703 "Data-Hora de Emissao posterior ao horario de
        recebimento" nos XMLs de teste em C:\\Softwares\\MIC).

        Em vez de assumir um desvio fixo, mede a diferença de relógio de
        verdade: compara o header HTTP 'Date' da resposta (hora do
        SERVIDOR nesse exato instante, gerada pelo servidor HTTP a partir
        do relógio TZ-independente da máquina -- não passa pelo
        datetime.now() bugado) contra o próprio campo DATA_HORA que
        getNFCe() devolveu (o valor suspeito, montado com datetime.now()
        do lado de dentro da view). NÃO compara contra o relógio desta
        máquina (frontend): esses dois já deveriam bater sempre (e batem),
        então essa comparação não pega o bug nenhuma vez -- só compara duas
        fontes que já concordam entre si. O que precisa ser comparado é
        exatamente o campo que pode estar errado (DATA_HORA) contra uma
        referência confiável da hora do servidor NAQUELE INSTANTE (Date
        header) -- não "quanto tempo faz que a venda aconteceu" (que pode
        ser dias, numa reemissão manual pelo histórico, e não pode ser
        confundido com relógio errado). Se autoanula (correção ~0) se o
        relógio do servidor algum dia for corrigido -- não depende de
        self.api.PROTOCOL nem de nenhum número cravado.

        O fix correto já existe no backend (pedido.DATA_HORA em vez de
        datetime.now(), ver views/pedido.py:getNFCe) e não depende do
        relógio do servidor pra nada -- ao contrário deste remendo, ele
        também não corrompe reemissão de pedido antigo. QUANDO ESSE FIX
        FOR DEPLOYADO EM PRODUÇÃO (serviço reiniciado, não só o arquivo
        trocado), ESTE MÉTODO (e a chamada acima) TÊM QUE SER REMOVIDOS --
        senão isso aqui vai "corrigir" uma DATA_HORA que já vai estar
        certa (inclusive a de pedidos antigos reemitidos), estragando ela.
        """
        from email.utils import parsedate_to_datetime

        dataHeader = result.headers.get('Date')

        if not dataHeader:
            return

        if not dados:
            return

        try:
            horaServidorConfiavel = parsedate_to_datetime(dataHeader)
            # Date HTTP é sempre GMT/UTC -- converte pro horário de
            # Brasília (fixo, sem horário de verão) pra comparar com
            # DATA_HORA, que vem formatado em hora do Brasil.
            horaServidorConfiavel = horaServidorConfiavel.astimezone(
                timezone(timedelta(hours=-3))
            ).replace(tzinfo=None)

            dataHoraRecebida = datetime.strptime(dados[0].DATA_HORA, '%d/%m/%Y %H:%M')
        except (ValueError, TypeError):
            return

        # Os dois lidos essencialmente no mesmo instante (a resposta acabou
        # de chegar) -- a diferença entre o que getNFCe() devolveu e a hora
        # confiável do servidor nesse instante é o desvio de relógio.
        desvio = dataHoraRecebida - horaServidorConfiavel

        # Só corrige desvio de verdade (relógio errado) -- diferenças de
        # poucos minutos são só latência de rede/processamento, não fuso
        # horário errado, e não devem gerar correção nenhuma.
        if abs(desvio) < timedelta(minutes=5):
            return

        for item in dados:
            dt = datetime.strptime(item.DATA_HORA, '%d/%m/%Y %H:%M') - desvio
            item.DATA_HORA = datetime.strftime(dt, '%d/%m/%Y %H:%M')

    def _montaDescontos(self, dados: List[dadosNFCe]) -> List[descontoItem]:
        rec = dados[0]
        retorno = []
        restante = rec.DESCONTO

        for idx, item in enumerate(dados):
            desconto = item.TOTAL if restante >= item.TOTAL else restante

            retorno.append(
                descontoItem(IDX=idx, VALOR_DESCONTO=desconto)
            )

            restante -= desconto

        return retorno

    # --------------------------------------------------------- montagem

    def _getIdentificacao(self, dados: List[dadosNFCe], contingencia: bool = False,
                           dhCont=None, justificativa: str = ''):
        import System
        from NFe.Classes.Informacoes.Identificacao import ide
        from NFe.Classes.Informacoes.Identificacao.Tipos import (
            TipoNFe, FinalidadeNFe, DestinoOperacao, TipoImpressao,
            ProcessoEmissao, ConsumidorFinal, PresencaComprador,
            IndicadorIntermediador, TipoEmissao
        )
        from DFe.Classes.Flags import ModeloDocumento

        rec = dados[0]

        try:
            serie = int(rec.SERIE_NF)
        except (TypeError, ValueError):
            serie = 1

        cNF = f'1{str(rec.NUMERO_NF).zfill(7)}'

        dEmi = datetime.strptime(rec.DATA_HORA, '%d/%m/%Y %H:%M')
        dotnetDEmi = System.DateTime(dEmi.year, dEmi.month, dEmi.day, dEmi.hour, dEmi.minute, 0)

        ehNFe = self.modelo == 55

        # NF-e 55: idDest depende de comparar o UF do destinatário com o do
        # emitente (interna/interestadual) — NFC-e é sempre venda local
        # (doInterna). indFinal também muda: venda pra pessoa jurídica não é
        # "consumidor final" pro Fisco (cfNao), diferente do balcão da NFC-e.
        ufDestino = (rec.UF or '').strip().upper()
        ufEmitente = self._configXml['enderUF'].strip().upper()

        obj = ide()
        obj.cUF = self._cfgServico.cUF
        obj.natOp = rec.NATUREZA_OPERACAO or 'VENDA DE MERCADORIA'
        obj.mod = ModeloDocumento.NFe if ehNFe else ModeloDocumento.NFCe
        obj.serie = serie
        obj.nNF = int(rec.NUMERO_NF)
        # tpNF pelo 1º dígito do CFOP (regra oficial CONFAZ, não específica
        # dessa venda): 1/2/3 = entrada, 5/6/7 = saída. Venda normal usa
        # sempre CFOP 5xxx/6xxx (saída) -- só muda se um dia esse motor
        # passar a emitir algo com CFOP de entrada (1xxx/2xxx/3xxx).
        cfopDigits = self.utils.onlyNumbers0(rec.CFOP)
        obj.tpNF = TipoNFe.tnEntrada if cfopDigits[:1] in ('1', '2', '3') else TipoNFe.tnSaida
        obj.cMunFG = int(rec.CODIGO_IBGE_EMITENTE)
        # Contingência offline da NFC-e (SEFAZ fora do ar): tpEmis muda de
        # Normal pra OffLine, e dhCont/xJust (quando entrou em contingência
        # e por quê) passam a ser obrigatórios — o resto do XML é igual.
        obj.tpEmis = TipoEmissao.teOffLine if contingencia else self._cfgServico.tpEmis
        obj.tpImp = TipoImpressao.tiRetrato if ehNFe else TipoImpressao.tiNFCe
        obj.cNF = cNF
        obj.tpAmb = self._cfgServico.tpAmb
        obj.finNFe = FinalidadeNFe.fnNormal
        obj.verProc = 'Zion_NFCe_Zeus'
        obj.indIntermed = IndicadorIntermediador.iiSemIntermediador
        obj.idDest = (
            DestinoOperacao.doInterna if not ehNFe or ufDestino == ufEmitente
            else DestinoOperacao.doInterestadual
        )
        # Offset explícito (Brasília, -03:00) em vez de deixar o
        # DateTimeOffset(DateTime) inferir do fuso horário configurado no
        # Windows da máquina — ver _offsetBrasilia().
        obj.dhEmi = System.DateTimeOffset(dotnetDEmi, _offsetBrasilia())
        obj.procEmi = ProcessoEmissao.peAplicativoContribuinte
        # indFinal precisa concordar com indIEDest (mesmo critério de
        # _getDestinatario: tem IE = contribuinte) -- a SEFAZ rejeita
        # (cStat 696, "Operacao com nao contribuinte deve indicar operacao
        # com consumidor final") uma NF-e pra destinatário SEM IE marcada
        # como cfNao. Contribuinte (com IE) mantém cfNao (venda pra
        # revenda, não é consumidor final) -- NFC-e (balcão) é sempre
        # cfConsumidorFinal, independente de IE.
        ieDestinatario = self.utils.onlyNumbers0(rec.IE) if rec.IE else ''
        obj.indFinal = (
            ConsumidorFinal.cfConsumidorFinal if not ehNFe or not ieDestinatario
            else ConsumidorFinal.cfNao
        )
        obj.indPres = PresencaComprador.pcPresencial

        if contingencia:
            obj.dhCont = dhCont
            obj.xJust = justificativa

        return obj

    def _getCRT(self, dados: List[dadosNFCe]):
        from NFe.Classes.Informacoes.Emitente import CRT

        try:
            return CRT(int(dados[0].CRT_EMITENTE))
        except (TypeError, ValueError):
            return CRT.SimplesNacional

    def _getEmitente(self, dados: List[dadosNFCe]):
        from NFe.Classes.Informacoes.Emitente import emit

        rec = dados[0]

        obj = emit()
        obj.CNPJ = self.utils.onlyNumbers0(rec.CNPJ_EMITENTE)
        obj.xNome = (rec.NOME_EMITENTE or '').strip()
        obj.xFant = (rec.NOME_FANTASIA_EMITENTE or '').strip()
        obj.IE = self.utils.onlyNumbers0(rec.IE_EMITENTE)
        obj.CRT = self._getCRT(dados)
        obj.enderEmit = self._getEnderecoEmitente(dados)

        return obj

    def _getEnderecoEmitente(self, dados: List[dadosNFCe]):
        from NFe.Classes.Informacoes.Emitente import enderEmit
        from DFe.Classes.Entidades import Estado

        rec = dados[0]

        numero = self.utils.onlyNumbers0(rec.NUMERO_ENDERECO) or 'SN'

        try:
            telefone = int(self.utils.onlyNumbers0(rec.TELEFONE_EMITENTE))
        except (TypeError, ValueError):
            telefone = 0

        obj = enderEmit()
        obj.xLgr = (rec.ENDERECO_EMITENTE or '').strip()
        obj.nro = numero
        obj.xCpl = ''
        obj.xBairro = (rec.BAIRRO_EMITENTE or '').strip()
        obj.cMun = int(rec.CODIGO_IBGE_EMITENTE)
        obj.xMun = (rec.CIDADE_EMITENTE or '').strip()
        obj.UF = getattr(Estado, rec.UF_EMITENTE.strip().upper())
        obj.CEP = self.utils.onlyNumbers0(rec.CEP_EMITENTE)
        obj.fone = telefone
        obj.cPais = 1058
        obj.xPais = 'BRASIL'

        return obj

    def _getDestinatario(self, dados: List[dadosNFCe]):
        from NFe.Classes.Informacoes.Destinatario import dest, indIEDest

        rec = dados[0]
        cpf = '' if not rec.CPF or rec.CPF == 'ISENTO' else self.utils.onlyNumbers0(rec.CPF)

        if not cpf:
            return None

        obj = dest()
        ehCnpj = len(cpf) == 14
        ie = self.utils.onlyNumbers0(rec.IE) if rec.IE else ''

        obj.CPF = '' if ehCnpj else cpf
        obj.CNPJ = cpf if ehCnpj else ''
        # xNome, se presente, não pode vir vazio (schema rejeita) -- venda
        # com CPF avulso (sem cadastro de cliente) chega aqui com
        # NOME_CLIENTE='', daí o fallback.
        obj.xNome = (rec.NOME_CLIENTE or '').strip() or 'CONSUMIDOR'

        if ie:
            obj.IE = ie
            obj.indIEDest = indIEDest.ContribuinteICMS
        else:
            obj.indIEDest = indIEDest.NaoContribuinte

        # enderDest é opcional (minOccurs=0) -- só monta quando há endereço
        # de verdade. Mesma venda com CPF avulso não tem ENDERECO cadastrado;
        # montar o grupo com xLgr vazio também rejeita (mesmo motivo do xNome).
        if (rec.ENDERECO or '').strip():
            obj.enderDest = self._getEnderecoDestinatario(dados)

        return obj

    def _getEnderecoDestinatario(self, dados: List[dadosNFCe]):
        from NFe.Classes.Informacoes.Destinatario import enderDest

        rec = dados[0]

        logradouro = (rec.ENDERECO or '').split(',')[0].strip()
        numero = self.utils.onlyNumbers0(rec.NUMERO_ENDERECO) or 'SN'

        ibge = rec.CODIGO_IBGE_DESTINATARIO or rec.CODIGO_IBGE_EMITENTE
        cep = self.utils.onlyNumbers0(rec.CEP) or self.utils.onlyNumbers0(rec.CEP_EMITENTE)
        bairro = (rec.BAIRRO or 'CENTRO').strip()

        obj = enderDest()
        obj.xLgr = logradouro
        obj.nro = numero
        obj.xBairro = bairro
        obj.cMun = int(ibge)
        obj.xMun = (rec.CIDADE or rec.CIDADE_EMITENTE or '').strip()
        obj.UF = (rec.UF or rec.UF_EMITENTE or '').strip()  # enderDest.UF é string, não enum Estado
        obj.CEP = cep
        obj.cPais = 1058
        obj.xPais = 'BRASIL'

        return obj

    def _informarICMS(self, crt, item: dadosNFCe, totalItem: float):
        from NFe.Classes.Informacoes.Detalhe.Tributacao.Estadual import (
            ICMS, ICMS00, ICMS40, ICMS60, ICMS90,
            ICMSSN102, ICMSSN201, ICMSSN500, ICMSSN900
        )
        from NFe.Classes.Informacoes.Detalhe.Tributacao.Estadual.Tipos import (
            DeterminacaoBaseIcms, OrigemMercadoria, Csosnicms, Csticms
        )
        from NFe.Classes.Informacoes.Emitente import CRT

        origem = OrigemMercadoria.OmNacional
        pICMS = item.ALIQ_ICMS or 0.0
        vICMS = round(totalItem * (pICMS / 100), 2)
        vBC = totalItem if pICMS > 0 else 0.0

        if crt == CRT.RegimeNormal:
            # CST de verdade, cadastrado em tb_tributo -- decide o grupo do
            # ICMS por ELE, não pelo valor de ALIQ_ICMS. Antes, qualquer
            # produto com ALIQ_ICMS=0 saía sempre como CST 60 (ICMS cobrado
            # por ST antes), mesmo quando o cadastro dizia 40/41/90 --
            # cigarro/bebida (CST 60 de verdade) e produto isento (CST 40)
            # ficavam idênticos na nota, divergindo do cadastro.
            #
            # CST via Csticms (enum), NÃO int puro -- desde o Python.NET 3,
            # atribuir int direto numa propriedade enum do DFe.NET lança
            # TypeError ("int can not be converted to Enum implicitly").
            # O código anterior (tipoICMS.CST = 0 / 60) nunca funcionou
            # com essa versão do pythonnet: toda emissão em Regime Normal
            # (CRT=3) quebrava, tanto no CST00 quanto no CST60.
            # str(int(...)) em vez de só .strip().zfill(2) -- o cadastro
            # grava CST com 3 dígitos (ex.: "000", "060"), e zfill(2) só
            # preenche à esquerda quando é MAIS CURTO que 2, nunca trunca
            # quando já é mais longo. "000" nunca batia com "00" e caía
            # sempre no fallback (CST 60), perdendo o ICMS de verdade do
            # cadastro.
            try:
                cstCodigo = str(int((item.CST or '0').strip())).zfill(2)
            except ValueError:
                cstCodigo = ''

            if cstCodigo == '00':
                tipoICMS = ICMS00()
                tipoICMS.CST = Csticms.Cst00
                tipoICMS.orig = origem
                tipoICMS.modBC = DeterminacaoBaseIcms.DbiValorOperacao
                tipoICMS.pICMS = _dec(pICMS)
                tipoICMS.vBC = _dec(vBC)
                tipoICMS.vICMS = _dec(vICMS)
            elif cstCodigo in ('40', '41', '50'):
                # Isenta/não tributada/suspensão -- mesmo grupo no layout
                # 4.00 (TCICMS40), só o CST em si muda.
                tipoICMS = ICMS40()
                tipoICMS.CST = getattr(Csticms, f'Cst{cstCodigo}')
                tipoICMS.orig = origem
            elif cstCodigo == '90':
                tipoICMS = ICMS90()
                tipoICMS.CST = Csticms.Cst90
                tipoICMS.orig = origem
                tipoICMS.modBC = DeterminacaoBaseIcms.DbiValorOperacao
                tipoICMS.pICMS = _dec(pICMS)
                tipoICMS.vBC = _dec(vBC)
                tipoICMS.vICMS = _dec(vICMS)
            else:
                # CST 60 (ICMS cobrado anteriormente por ST) -- cobre
                # também qualquer código não mapeado acima, mesmo
                # comportamento (único suportado) de antes dessa correção.
                tipoICMS = ICMS60()
                tipoICMS.CST = Csticms.Cst60
                tipoICMS.orig = origem
                tipoICMS.vBCSTRet = _dec(0)
                tipoICMS.vICMSSTRet = _dec(0)
                tipoICMS.pST = _dec(0)
                tipoICMS.vICMSSubstituto = _dec(0)
        else:
            codigo = (item.CST[1:] if item.CST and len(item.CST) > 1 else '').strip()
            csosn = getattr(Csosnicms, f'Csosn{codigo}', Csosnicms.Csosn102)

            if csosn == Csosnicms.Csosn102:
                tipoICMS = ICMSSN102()
                tipoICMS.CSOSN = csosn
            elif csosn == Csosnicms.Csosn201:
                tipoICMS = ICMSSN201()
                tipoICMS.CSOSN = csosn
            elif csosn == Csosnicms.Csosn500:
                tipoICMS = ICMSSN500()
                tipoICMS.CSOSN = csosn
            elif csosn == Csosnicms.Csosn900:
                tipoICMS = ICMSSN900()
                tipoICMS.CSOSN = csosn
            else:
                tipoICMS = ICMSSN102()
                tipoICMS.CSOSN = Csosnicms.Csosn102

            tipoICMS.orig = origem

        obj = ICMS()
        obj.TipoICMS = tipoICMS

        return obj, vBC, vICMS

    def _informarPIS(self, item: dadosNFCe, totalItem: float):
        from NFe.Classes.Informacoes.Detalhe.Tributacao.Federal import (
            PIS, PISAliq, PISNT, PISOutr
        )
        from NFe.Classes.Informacoes.Detalhe.Tributacao.Federal.Tipos import CSTPIS

        codigo = (item.CST_PIS or '').strip().zfill(2)
        cst = getattr(CSTPIS, f'pis{codigo}', CSTPIS.pis49)
        pPIS = item.ALIQ_PIS or 0.0
        vPIS = round(totalItem * (pPIS / 100), 2) if pPIS > 0 else 0.0

        naoTributado = ('04', '05', '06')

        if codigo in naoTributado:
            tipo = PISNT()
            tipo.CST = cst
        elif codigo == '49':
            tipo = PISOutr()
            tipo.CST = cst
            tipo.vBC = _dec(totalItem if pPIS > 0 else 0.0)
            tipo.pPIS = _dec(pPIS)
            tipo.vPIS = _dec(vPIS)
        else:
            tipo = PISAliq()
            tipo.CST = cst
            tipo.vBC = _dec(totalItem if pPIS > 0 else 0.0)
            tipo.pPIS = _dec(pPIS)
            tipo.vPIS = _dec(vPIS)

        obj = PIS()
        obj.TipoPIS = tipo

        return obj, vPIS

    def _informarCOFINS(self, item: dadosNFCe, totalItem: float):
        from NFe.Classes.Informacoes.Detalhe.Tributacao.Federal import (
            COFINS, COFINSAliq, COFINSNT, COFINSOutr
        )
        from NFe.Classes.Informacoes.Detalhe.Tributacao.Federal.Tipos import CSTCOFINS

        codigo = (item.CST_COFINS or '').strip().zfill(2)
        cst = getattr(CSTCOFINS, f'cofins{codigo}', CSTCOFINS.cofins49)
        pCOFINS = item.ALIQ_COFINS or 0.0
        vCOFINS = round(totalItem * (pCOFINS / 100), 2) if pCOFINS > 0 else 0.0

        naoTributado = ('04', '05', '06')

        if codigo in naoTributado:
            tipo = COFINSNT()
            tipo.CST = cst
        elif codigo == '49':
            tipo = COFINSOutr()
            tipo.CST = cst
            tipo.vBC = _dec(totalItem if pCOFINS > 0 else 0.0)
            tipo.pCOFINS = _dec(pCOFINS)
            tipo.vCOFINS = _dec(vCOFINS)
        else:
            tipo = COFINSAliq()
            tipo.CST = cst
            tipo.vBC = _dec(totalItem if pCOFINS > 0 else 0.0)
            tipo.pCOFINS = _dec(pCOFINS)
            tipo.vCOFINS = _dec(vCOFINS)

        obj = COFINS()
        obj.TipoCOFINS = tipo

        return obj, vCOFINS

    def _getProduto(self, i: int, item: dadosNFCe, desconto: float, frete: float):
        from NFe.Classes.Informacoes.Detalhe import prod, IndicadorTotal
        from DFe.Classes.Flags import TipoAmbiente

        obj = prod()
        obj.cProd = str(item.ID_PRODUTO).zfill(5)
        obj.cEAN = (item.CODIGO_PRODUTO or '').strip() or 'SEM GTIN'

        # Exigência da SEFAZ em homologação: a descrição do PRIMEIRO item
        # precisa ser exatamente esse texto, senão rejeita (cStat 373) — foi
        # exatamente o que aconteceu na tentativa real (produto de verdade
        # no lugar desse texto fixo).
        if i == 0 and self._cfgServico.tpAmb == TipoAmbiente.Homologacao:
            obj.xProd = 'NOTA FISCAL EMITIDA EM AMBIENTE DE HOMOLOGACAO - SEM VALOR FISCAL'
        else:
            obj.xProd = (item.PRODUTO or '').strip()
        obj.NCM = self.utils.onlyNumbers0(item.NCM)
        obj.CFOP = int(self.utils.onlyNumbers0(item.CFOP))
        obj.uCom = 'UN'
        obj.qCom = _dec(item.QTDE)
        obj.vUnCom = _dec(item.PRECO)
        obj.vProd = _dec(item.TOTAL)
        obj.vDesc = _dec(desconto)
        obj.cEANTrib = (item.CODIGO_PRODUTO or '').strip() or 'SEM GTIN'
        obj.uTrib = 'UN'
        obj.qTrib = _dec(item.QTDE)
        obj.vUnTrib = _dec(item.PRECO)
        obj.vOutro = _dec(0)
        obj.vFrete = _dec(frete)
        obj.indTot = IndicadorTotal.ValorDoItemCompoeTotalNF

        if item.CEST:
            obj.CEST = item.CEST.strip().zfill(7)

        return obj

    def _getDetalhe(self, i: int, crt, item: dadosNFCe, desconto: float, frete: float):
        from NFe.Classes.Informacoes.Detalhe import det
        from NFe.Classes.Informacoes.Detalhe.Tributacao import imposto

        totalItem = round((item.PRECO * item.QTDE) - desconto, 2)

        icms, vBC, vICMS = self._informarICMS(crt, item, totalItem)
        pis, vPIS = self._informarPIS(item, totalItem)
        cofins, vCOFINS = self._informarCOFINS(item, totalItem)

        obj = det()
        obj.nItem = i + 1
        obj.prod = self._getProduto(i, item, desconto, frete)

        obj.imposto = imposto()
        obj.imposto.ICMS = icms
        obj.imposto.PIS = pis
        obj.imposto.COFINS = cofins

        return obj, vBC, vICMS, vPIS, vCOFINS

    def _getTotal(self, dados: List[dadosNFCe], somaVBC: float, somaVICMS: float,
                  somaVPIS: float, somaVCOFINS: float, taxaEntrega: float):
        from NFe.Classes.Informacoes.Total import total, ICMSTot

        rec = dados[0]

        somaProdutos = round(sum(item.TOTAL for item in dados), 2)
        vDesc = rec.DESCONTO or 0.0
        vNF = round((somaProdutos + taxaEntrega) - vDesc, 2)

        icmsTot = ICMSTot()
        icmsTot.vBC = _dec(somaVBC)
        icmsTot.vICMS = _dec(somaVICMS)
        icmsTot.vICMSDeson = _dec(0)
        icmsTot.vFCPUFDest = _dec(0)
        icmsTot.vICMSUFDest = _dec(0)
        icmsTot.vICMSUFRemet = _dec(0)
        icmsTot.vBCST = _dec(0)
        icmsTot.vST = _dec(0)
        icmsTot.vFCPST = _dec(0)
        icmsTot.vFCPSTRet = _dec(0)
        icmsTot.vProd = _dec(somaProdutos)
        icmsTot.vFrete = _dec(taxaEntrega)
        icmsTot.vSeg = _dec(0)
        icmsTot.vDesc = _dec(vDesc)
        icmsTot.vII = _dec(0)
        icmsTot.vIPI = _dec(0)
        icmsTot.vIPIDevol = _dec(0)
        icmsTot.vPIS = _dec(somaVPIS)
        icmsTot.vCOFINS = _dec(somaVCOFINS)
        icmsTot.vOutro = _dec(0)
        icmsTot.vNF = _dec(vNF)
        icmsTot.vFCP = _dec(0)

        obj = total()
        obj.ICMSTot = icmsTot

        return obj, vNF

    def _getTransporte(self):
        from NFe.Classes.Informacoes.Transporte import transp, ModalidadeFrete

        obj = transp()
        obj.modFrete = ModalidadeFrete.mfSemFrete  # NFC-e não pode ter frete

        return obj

    def _getPagamento(self, dados: List[dadosNFCe], vNF: float):
        from NFe.Classes.Informacoes.Pagamento import pag, detPag, FormaPagamento
        from System.Collections.Generic import List as NetList

        rec = dados[0]

        formaPagto = rec.FORMA_PAGTO[0].DESCRICAO if rec.FORMA_PAGTO else ''

        encontrados = [
            item for item in self.pagamentos
            if formaPagto.lower() in item.DESCRICAO.lower()
        ]

        codigo = int(encontrados[0].CODIGO) if encontrados else 1

        # "Ajudinha pro lojista": crédito, débito e PIX sem TEF configurado
        # saem como tPag=05 (Crédito Loja) em vez do código específico (03
        # crédito / 04 débito / 17 PIX) -- evita declarar um meio de
        # pagamento específico sem ter como sustentar isso perante a SEFAZ
        # (sem CNPJ da credenciadora/bandeira/autorização, que a loja não
        # tem disponível nesse caso). Mesma regra do PDV principal (Zion
        # PDV Nativo).
        ehSemTEF = formaPagto.strip().upper() in ('CREDITO', 'DEBITO', 'PIX')
        usaTEF = bool(self.cx and getattr(self.cx, 'prefs', None) and getattr(self.cx.prefs, 'TEF', False))

        if ehSemTEF and not usaTEF:
            codigo = 5  # Crédito Loja

        ehDevolucao = 'devolu' in (rec.NATUREZA_OPERACAO or '').lower()

        detPagamento = detPag()

        if ehDevolucao:
            detPagamento.tPag = FormaPagamento.fpSemPagamento
            detPagamento.vPag = _dec(0)
        else:
            detPagamento.tPag = FormaPagamento(codigo)
            detPagamento.vPag = _dec(vNF)

        detList = NetList[detPag]()
        detList.Add(detPagamento)

        pagamento = pag()
        pagamento.detPag = detList

        lista = NetList[pag]()
        lista.Add(pagamento)

        return lista

    def _getResponsavelTecnico(self):
        from Shared.NFe.Classes.Informacoes.InfRespTec import infRespTec

        obj = infRespTec()
        obj.CNPJ = '00000000000000'
        obj.email = 'contato@exemplo.com'
        obj.fone = '11999999999'
        obj.xContato = 'Responsavel Tecnico'

        return obj

    def _montaNFe(self, dados: List[dadosNFCe], contingencia: bool = False,
                  dhCont=None, justificativa: str = ''):
        from NFe.Classes import NFe as NFeClasse
        from NFe.Classes.Informacoes import infNFe
        from System.Collections.Generic import List as NetList
        from NFe.Classes.Informacoes.Detalhe import det

        crt = self._getCRT(dados)
        descontos = self._montaDescontos(dados)

        rec = dados[0]
        taxaEntrega = (rec.TAXA_ENTREGA or 0.0) if rec.FATURAR_TAXA_ENTREGA == 1 else 0.0

        itens = NetList[det]()

        somaVBC = 0.0
        somaVICMS = 0.0
        somaVPIS = 0.0
        somaVCOFINS = 0.0

        for i, item in enumerate(dados):
            frete = taxaEntrega if i == 0 else 0.0

            detalhe, vBC, vICMS, vPIS, vCOFINS = self._getDetalhe(
                i, crt, item, descontos[i].VALOR_DESCONTO, frete
            )

            itens.Add(detalhe)

            somaVBC += vBC
            somaVICMS += vICMS
            somaVPIS += vPIS
            somaVCOFINS += vCOFINS

        totalObj, vNF = self._getTotal(
            dados, round(somaVBC, 2), round(somaVICMS, 2),
            round(somaVPIS, 2), round(somaVCOFINS, 2), taxaEntrega
        )

        obj = infNFe()
        obj.versao = '4.00'
        obj.ide = self._getIdentificacao(
            dados, contingencia=contingencia, dhCont=dhCont, justificativa=justificativa
        )
        obj.emit = self._getEmitente(dados)
        obj.dest = self._getDestinatario(dados)
        obj.det = itens
        obj.total = totalObj
        obj.transp = self._getTransporte()
        obj.pag = self._getPagamento(dados, vNF)
        obj.infRespTec = self._getResponsavelTecnico()

        nfe = NFeClasse()
        nfe.infNFe = obj

        return nfe, vNF

    def _adicionaQrCode(self, nfe):
        # ObterUrlConsulta/ObterUrlQrCode são métodos de extensão do C#
        # (static class ExtinfNFeSupl) — o pythonnet não os expõe como
        # métodos de instância, então chamamos a classe estática direto.
        from NFe.Classes import infNFeSupl
        from NFe.Utils import VersaoQrCode
        from NFe.Utils.InformacoesSuplementares import ExtinfNFeSupl

        nfe.infNFeSupl = infNFeSupl()
        nfe.infNFeSupl.urlChave = ExtinfNFeSupl.ObterUrlConsulta(
            nfe.infNFeSupl, nfe, VersaoQrCode.QrCodeVersao2
        )
        nfe.infNFeSupl.qrCode = ExtinfNFeSupl.ObterUrlQrCode(
            nfe.infNFeSupl,
            nfe,
            VersaoQrCode.QrCodeVersao2,
            self._configXml['cIdToken'],
            self._configXml['csc'],
            self._cfgServico.Certificado
        )

    # ---------------------------------------------- montagem local (sem pedido)

    def _lerCacheLocal(self, nomeArquivo: str) -> list:
        caminho = os.path.join('json_temp', nomeArquivo)

        if not os.path.exists(caminho):
            return []

        with open(caminho, 'r', encoding='utf-8') as fi:
            return json.loads(fi.read())

    def _pastaXmlsAutorizados(self) -> str:
        pasta = os.path.join(_ZEUS_DIR, 'XMLs', 'autorizadas')
        os.makedirs(pasta, exist_ok=True)

        return pasta

    def _prefixoArquivo(self) -> str:
        return 'NFe' if self.modelo == 55 else 'NFCe'

    def _serieAtual(self):
        return self._configOperacional.SERIE_NFE if self.modelo == 55 else self._configOperacional.SERIE_NFCE

    def proximoNumeroNF(self) -> int:
        # Número controlado localmente: em vez de um contador à parte (que
        # pode dessincronizar), escaneia os XMLs já autorizados e gravados
        # nessa pasta e usa o maior número + 1. Pasta vazia => começa em 1.
        # NF-e (55) e NFC-e (65) têm série e prefixo de arquivo diferentes,
        # então nunca disputam o mesmo número.
        #
        # O app principal (caixa) e o bot de faturamento (botFaturamento/)
        # são processos separados e podem chamar isso ao mesmo tempo —
        # sem trava, os dois podem ler o mesmo "maior número" antes de
        # qualquer um gravar, e emitir duas notas com o número duplicado.
        # A trava + reserva (grava já um placeholder com esse número)
        # fecham essa brecha; ela é rápida (só ler a pasta + gravar um
        # arquivo pequeno), a assinatura/envio pra SEFAZ acontece DEPOIS,
        # fora da trava — não serializa o caixa esperando o bot nem vice-versa.
        serie = self._serieAtual()
        prefixo = self._prefixoArquivo()
        padrao = re.compile(rf'^{prefixo}_{serie}_(\d+)\.xml$')
        caminhoLock = os.path.join(self._pastaXmlsAutorizados(), '.numeracao.lock')

        with TravaArquivo(caminhoLock):
            maior = 0

            for nome in os.listdir(self._pastaXmlsAutorizados()):
                m = padrao.match(nome)

                if m:
                    maior = max(maior, int(m.group(1)))

            numeroReservado = maior + 1

            caminho = os.path.join(
                self._pastaXmlsAutorizados(), f'{prefixo}_{serie}_{numeroReservado:09d}.xml'
            )

            with open(caminho, 'w', encoding='utf-8') as fi:
                fi.write('<!-- RESERVADO: aguardando emissão -->')

        return numeroReservado

    def _gravaXmlAutorizado(self, numeroNF: int, xmlAutorizado: str):
        serie = self._serieAtual()
        prefixo = self._prefixoArquivo()

        caminho = os.path.join(
            self._pastaXmlsAutorizados(), f'{prefixo}_{serie}_{numeroNF:09d}.xml'
        )

        with open(caminho, 'w', encoding='utf-8') as fi:
            fi.write(xmlAutorizado)

    def _limpaReservaSeNaoAutorizada(self, numeroNF: int):
        # proximoNumeroNF() grava um placeholder ("<!-- RESERVADO... -->")
        # ao reservar o número, ANTES de assinar/enviar (ver comentário
        # lá) -- se a emissão termina sem autorizar (rejeitada, erro de
        # comunicação sem virar contingência, protocolo não confirmado),
        # esse placeholder nunca é sobrescrito por _gravaXmlAutorizado() e
        # fica pra sempre em XMLs/autorizadas/ como um XML "em branco".
        # Chamado em todo caminho de falha que NUNCA gravou um XML de
        # verdade pra esse número -- só apaga se o conteúdo ainda for
        # exatamente o placeholder, nunca um XML de verdade (autorizado ou
        # assinado em contingência) que já tenha sido gravado por cima.
        try:
            serie = self._serieAtual()
            prefixo = self._prefixoArquivo()

            caminho = os.path.join(
                self._pastaXmlsAutorizados(), f'{prefixo}_{serie}_{numeroNF:09d}.xml'
            )

            if not os.path.exists(caminho):
                return

            with open(caminho, 'r', encoding='utf-8') as fi:
                conteudo = fi.read()

            if 'RESERVADO' in conteudo and 'aguardando emiss' in conteudo:
                os.remove(caminho)
        except Exception:
            pass

    def _pastaLogEnvios(self) -> str:
        # Separada da pasta de autorizadas: aqui grava TODA tentativa (o que
        # foi enviado e o que voltou), autorizada ou não — pra dar pra
        # inspecionar exatamente o que foi mandado pra SEFAZ mesmo quando
        # rejeita ou dá erro de comunicação.
        pasta = os.path.join(_ZEUS_DIR, 'XMLs', 'enviados')
        os.makedirs(pasta, exist_ok=True)

        return pasta

    def _gravaLogEnvio(self, numeroNF: int, sufixo: str, conteudo: str):
        if not conteudo:
            return

        agora = datetime.strftime(datetime.now(), '%Y%m%d_%H%M%S')
        serie = self._serieAtual()
        prefixo = self._prefixoArquivo()

        caminho = os.path.join(
            self._pastaLogEnvios(),
            f'{agora}_{prefixo}_{serie}_{numeroNF:09d}_{sufixo}.xml'
        )

        try:
            with open(caminho, 'w', encoding='utf-8') as fi:
                fi.write(conteudo)
        except Exception as ex:
            print(f'[NFCeZeus] Falha ao gravar log de {sufixo} do pedido: {ex}')

    def montaDadosLocais(self, pedidoDict: dict, itemsDict: List[dict],
                          pagamentosDict: List[dict], cpf: str) -> List[dadosNFCe]:
        # Monta a mesma estrutura que getDadosNFCe() traria do backend, mas
        # 100% localmente: produtos.json + tributos.json (cacheados por
        # atualizaTabelas) + Zeus/configuracao.xml (emitente), sem depender
        # de NUMERO_PEDIDO. Usado quando a NFC-e precisa ser emitida ANTES
        # de gravar o pedido na fila.
        produtos = {p['ID_PRODUTO']: p for p in self._lerCacheLocal('produtos.json')}
        tributos = {t['ID_TRIBUTO']: t for t in self._lerCacheLocal('tributos.json')}

        # numeroNF só é reservado (proximoNumeroNF() grava a reserva de
        # verdade em XMLs/autorizadas/) DEPOIS que todo item validar
        # abaixo -- ver o patch de NUMERO_NF no fim do método. Reservar
        # aqui antes deixava um placeholder órfão toda vez que um produto/
        # tributo mal cadastrado abortava a montagem (bug relatado: cada
        # tentativa rejeitada "gastava" um número, mesmo sem nunca chegar
        # a assinar/enviar nada pra SEFAZ).
        hoje = datetime.strftime(datetime.now(), '%d/%m/%Y %H:%M')

        formaPagto = [
            FORMAS_PAGTO_IMPRESSAO(
                DESCRICAO=item['FORMA_PAGTO'],
                VALOR=self.utils.currencyFormat(item['VALOR_PAGO'])
            )
            for item in pagamentosDict
        ]

        taxaEntrega = pedidoDict.get('TAXA_ENTREGA') or 0.0

        retorno = []

        for item in itemsDict:
            # ID_PRODUTO chega como string do carrinho (célula da UI, nunca
            # convertida em saveOrder), enquanto produtos.json/tributos.json
            # vêm do JSON como int — sem normalizar aqui o lookup por chave
            # sempre falha (mesmo produto existindo).
            idProduto = int(item['ID_PRODUTO'])
            idTributo = int(item['ID_TRIBUTO'])

            produto = produtos.get(idProduto)
            tributo = tributos.get(idTributo)

            if produto is None:
                raise Exception(
                    f"Produto {idProduto} não encontrado em "
                    "json_temp/produtos.json. Clique em \"Atualizar tabelas\"."
                )

            if tributo is None:
                raise Exception(
                    f"Tributo {idTributo} não encontrado em "
                    "json_temp/tributos.json. Clique em \"Atualizar tabelas\"."
                )

            retorno.append(dadosNFCe(
                NUMERO_COMANDA=0,
                CPF=cpf or 'ISENTO',
                IE='',
                DATA_HORA=hoje,
                NOME_CLIENTE='',
                ENDERECO='',
                BAIRRO='',
                CIDADE='',
                FORMA_PAGTO=formaPagto,
                NCM=tributo['NCM'],
                CFOP=tributo['CFOP'],
                NATUREZA_OPERACAO='VENDA DE MERCADORIA',
                # cEAN/cEANTrib exigem um GTIN válido ou "SEM GTIN" — nunca o
                # código interno do produto (schema rejeita qualquer outra
                # coisa). _getProduto() já cai em "SEM GTIN" quando vazio,
                # mesmo padrão que o motor ACBr usa hoje.
                CODIGO_PRODUTO='',
                PRODUTO=produto['DESCRICAO_PRODUTO'],
                QTDE=item['QTDE'],
                PRECO=item['PRECO_UNITARIO'],
                TOTAL=item['VALOR_TOTAL'],
                DESCONTO=pedidoDict.get('DESCONTO') or 0.0,
                TOTAL_QTDE=0,
                TOTAL_VALOR=item['VALOR_TOTAL'],
                TROCO=pedidoDict.get('TROCO') or 0.0,
                COMENTARIOS='',
                TELEFONE='',
                ID_EMPRESA=1,
                NUMERO_NF=0,  # preenchido abaixo, só após validar todo item
                SERIE_NF=str(self._configOperacional.SERIE_NFCE),
                CNPJ_EMITENTE=self._configXml['emitCNPJ'],
                SERIAL_PROTOCOLO='',
                NOME_EMITENTE=self._configXml['emitXNome'],
                NOME_FANTASIA_EMITENTE=self._configXml['emitXFant'],
                IE_EMITENTE=self._configXml['emitIE'],
                ENDERECO_EMITENTE=self._configXml['enderXLgr'],
                BAIRRO_EMITENTE=self._configXml['enderXBairro'],
                CEP_EMITENTE=self._configXml['enderCEP'],
                CIDADE_EMITENTE=self._configXml['enderXMun'],
                UF_EMITENTE=self._configXml['enderUF'],
                CRT_EMITENTE=self._configXml['emitCRT'],
                TELEFONE_EMITENTE=self._configXml['enderFone'],
                NUMERO_ENDERECO=self._configXml['enderNro'],
                UF='',
                CEP='',
                EMAIL_CLIENTE='',
                ENDERECO_TRANSPORTE='',
                UF_TRANSPORTE='',
                IE_TRANSPORTE='',
                CNPJ_TRANSPORTE='',
                CIDADE_TRANSPORTE='',
                NOME_FANTASIA_TRANSPORTE='',
                NOME_TRANSPORTE='',
                XML='',
                CHAVE='',
                CODIGO_IBGE_EMITENTE=self._configXml['enderCMun'],
                CODIGO_IBGE_DESTINATARIO='',
                DATA_AUTORIZACAO_NFCE='',
                ASSINATURA_NFCE='',
                CST=tributo['CST'],
                ALIQ_ICMS=tributo['ALIQ_ICMS'],
                ALIQ_INTERNA_ICMS=0.0,
                MODO_BASE_CALCULO_ICMS_ST=0.0,
                IVA=0.0,
                CST_IPI='',
                ALIQ_IPI=0.0,
                CST_PIS=tributo['CST_PIS'],
                ALIQ_PIS=tributo['ALIQ_PIS'],
                CST_COFINS=tributo['CST_COFINS'],
                ALIQ_COFINS=tributo['ALIQ_COFINS'],
                CEST=tributo['CEST'],
                CBS=0.0,
                IBS=0.0,
                ISERV=0.0,
                PROTOCOLO='',
                FATURAR_TAXA_ENTREGA=1 if taxaEntrega > 0 else 0,
                pFCP=0.0,
                GERAR_DANFE=1,
                DADOS_ADICIONAIS='',
                DEVOLUCAO=False,
                CHAVE_NF_DEVOLUCAO='',
                ID_TRANSPORTE=0,
                ID_TRIBUTO=idTributo,
                vBCSTRet=0.0,
                vICMSRet=0.0,
                pST=0.0,
                TAXA_ENTREGA=taxaEntrega,
                ID_PRODUTO=idProduto
            ))

        # Só agora, com todo item validado, reserva o número de verdade
        # (ver comentário no início do método).
        numeroNF = self.proximoNumeroNF()

        for dados in retorno:
            dados.NUMERO_NF = numeroNF

        return retorno

    # -------------------------------------------------- NF-e 55 (dest. PJ)

    def _ajustaCfopParaDestino(self, cfop: str, mesmoEstado: bool) -> str:
        # tb_tributo só guarda um CFOP (o de operação interna, 5xxx). Pra
        # venda interestadual o primeiro dígito vira 6 — é a conversão
        # padrão (5405 => 6405 etc.); não cobre casos especiais (ST,
        # exportação...), só a regra geral de venda de mercadoria.
        cfop = (cfop or '').strip()

        if mesmoEstado or not cfop or cfop[0] != '5':
            return cfop

        return '6' + cfop[1:]

    def _buscaIbgeDestinatario(self, uf: str, municipio: str) -> str:
        ufEmit = self._configXml['enderUF'].strip().upper()
        munEmit = self._configXml['enderXMun'].strip().upper()
        uf = (uf or '').strip().upper()
        municipio = (municipio or '').strip().upper()

        if uf == ufEmit and municipio == munEmit:
            return self._configXml['enderCMun']

        try:
            result = self.api.makeRequest(
                "get", f"{self.api.url}buscaIbgeMunicipio",
                filtroMunicipio(UF=uf, MUNICIPIO=municipio).__dict__
            )

            if result is not None and result.status_code == 200:
                codigo = result.json()

                if codigo:
                    return codigo
        except Exception:
            pass

        raise Exception(
            f'Código IBGE não encontrado para {municipio}/{uf} (tabela '
            'tb_municipio). Cadastre esse município antes de emitir a NF-e.'
        )

    def montaDadosLocaisNFe(self, pedido, cliente, endereco) -> List[dadosNFCe]:
        # Monta os dados de uma NF-e modelo 55 (venda pra pessoa jurídica
        # identificada) a partir de um pedido JÁ salvo — editPedido, com
        # .ITEMS/.PAGAMENTOS já carregados pela tela de histórico — mais o
        # cadastro completo do cliente/endereço (destinatário). Diferente
        # de montaDadosLocais() (NFC-e): aqui o destinatário é obrigatório
        # e precisa de CPF/CNPJ, endereço e código IBGE completos.
        tributos = {t['ID_TRIBUTO']: t for t in self._lerCacheLocal('tributos.json')}

        # numeroNF só é reservado depois de validar cliente/endereço/
        # tributo de cada item -- mesmo motivo de montaDadosLocais() (ver
        # comentário lá): reservar antes deixava um placeholder órfão
        # toda vez que essa validação abortava a montagem.
        hoje = datetime.strftime(datetime.now(), '%d/%m/%Y %H:%M')

        cpfCnpj = self.utils.onlyNumbers0(cliente.CPF) if cliente.CPF else ''

        if not cpfCnpj:
            raise Exception(
                f'Cliente "{cliente.NOME_CLIENTE}" sem CPF/CNPJ cadastrado — '
                'obrigatório pra emitir NF-e modelo 55.'
            )

        enderecoCliente = endereco.ENDERECO if endereco else cliente.ENDERECO_CLIENTE
        numeroCliente = endereco.NUMERO_ENDERECO if endereco else cliente.NUMERO_ENDERECO
        bairroCliente = endereco.BAIRRO if endereco else cliente.BAIRRO_CLIENTE
        municipioCliente = endereco.MUNICIPIO if endereco else cliente.MUNICIPIO_CLIENTE
        ufCliente = (endereco.UF if endereco else cliente.UF_CLIENTE) or ''
        cepCliente = endereco.CEP if endereco else cliente.CEP_CLIENTE

        if not municipioCliente or not ufCliente:
            raise Exception(
                f'Cliente "{cliente.NOME_CLIENTE}" sem endereço (cidade/UF) '
                'cadastrado — obrigatório pra emitir NF-e modelo 55.'
            )

        mesmoEstado = ufCliente.strip().upper() == self._configXml['enderUF'].strip().upper()
        codigoIbgeDestinatario = self._buscaIbgeDestinatario(ufCliente, municipioCliente)

        formaPagto = [
            FORMAS_PAGTO_IMPRESSAO(
                DESCRICAO=item.FORMA_PAGTO,
                VALOR=self.utils.currencyFormat(item.VALOR_PAGO)
            )
            for item in pedido.PAGAMENTOS
        ]

        taxaEntrega = pedido.TAXA_ENTREGA or 0.0

        retorno = []

        for item in pedido.ITEMS:
            tributo = tributos.get(item.ID_TRIBUTO)

            if tributo is None:
                raise Exception(
                    f"Tributo {item.ID_TRIBUTO} não encontrado em "
                    "json_temp/tributos.json. Clique em \"Atualizar tabelas\"."
                )

            retorno.append(dadosNFCe(
                NUMERO_COMANDA=pedido.NUMERO_PEDIDO,
                CPF=cpfCnpj,
                IE=self.utils.onlyNumbers0(cliente.IE) if cliente.IE else '',
                DATA_HORA=hoje,
                NOME_CLIENTE=cliente.NOME_CLIENTE,
                ENDERECO=f'{enderecoCliente}, {numeroCliente}'.strip(', '),
                BAIRRO=bairroCliente,
                CIDADE=municipioCliente,
                FORMA_PAGTO=formaPagto,
                NCM=tributo['NCM'],
                CFOP=self._ajustaCfopParaDestino(tributo['CFOP'], mesmoEstado),
                NATUREZA_OPERACAO='VENDA DE MERCADORIA',
                CODIGO_PRODUTO='',
                PRODUTO=item.DESCRICAO_PRODUTO,
                QTDE=item.QTDE,
                PRECO=item.PRECO,
                TOTAL=item.TOTAL,
                DESCONTO=pedido.VALOR_DESCONTO or 0.0,
                TOTAL_QTDE=0,
                TOTAL_VALOR=item.TOTAL,
                TROCO=pedido.VALOR_TROCO or 0.0,
                COMENTARIOS='',
                TELEFONE=self.utils.onlyNumbers0(cliente.TELEFONE_CLIENTE) if cliente.TELEFONE_CLIENTE else '',
                ID_EMPRESA=1,
                NUMERO_NF=0,  # preenchido abaixo, só após validar todo item
                SERIE_NF=str(self._configOperacional.SERIE_NFE),
                CNPJ_EMITENTE=self._configXml['emitCNPJ'],
                SERIAL_PROTOCOLO='',
                NOME_EMITENTE=self._configXml['emitXNome'],
                NOME_FANTASIA_EMITENTE=self._configXml['emitXFant'],
                IE_EMITENTE=self._configXml['emitIE'],
                ENDERECO_EMITENTE=self._configXml['enderXLgr'],
                BAIRRO_EMITENTE=self._configXml['enderXBairro'],
                CEP_EMITENTE=self._configXml['enderCEP'],
                CIDADE_EMITENTE=self._configXml['enderXMun'],
                UF_EMITENTE=self._configXml['enderUF'],
                CRT_EMITENTE=self._configXml['emitCRT'],
                TELEFONE_EMITENTE=self._configXml['enderFone'],
                NUMERO_ENDERECO=self._configXml['enderNro'],
                UF=ufCliente,
                CEP=self.utils.onlyNumbers0(cepCliente) if cepCliente else '',
                EMAIL_CLIENTE=cliente.EMAIL_CLIENTE or '',
                ENDERECO_TRANSPORTE='',
                UF_TRANSPORTE='',
                IE_TRANSPORTE='',
                CNPJ_TRANSPORTE='',
                CIDADE_TRANSPORTE='',
                NOME_FANTASIA_TRANSPORTE='',
                NOME_TRANSPORTE='',
                XML='',
                CHAVE='',
                CODIGO_IBGE_EMITENTE=self._configXml['enderCMun'],
                CODIGO_IBGE_DESTINATARIO=codigoIbgeDestinatario,
                DATA_AUTORIZACAO_NFCE='',
                ASSINATURA_NFCE='',
                CST=tributo['CST'],
                ALIQ_ICMS=tributo['ALIQ_ICMS'],
                ALIQ_INTERNA_ICMS=0.0,
                MODO_BASE_CALCULO_ICMS_ST=0.0,
                IVA=0.0,
                CST_IPI='',
                ALIQ_IPI=0.0,
                CST_PIS=tributo['CST_PIS'],
                ALIQ_PIS=tributo['ALIQ_PIS'],
                CST_COFINS=tributo['CST_COFINS'],
                ALIQ_COFINS=tributo['ALIQ_COFINS'],
                CEST=tributo['CEST'],
                CBS=0.0,
                IBS=0.0,
                ISERV=0.0,
                PROTOCOLO='',
                FATURAR_TAXA_ENTREGA=1 if taxaEntrega > 0 else 0,
                pFCP=0.0,
                GERAR_DANFE=1,
                DADOS_ADICIONAIS='',
                DEVOLUCAO=False,
                CHAVE_NF_DEVOLUCAO='',
                ID_TRANSPORTE=pedido.ID_TRANSPORTE or 0,
                ID_TRIBUTO=item.ID_TRIBUTO,
                vBCSTRet=0.0,
                vICMSRet=0.0,
                pST=0.0,
                TAXA_ENTREGA=taxaEntrega,
                ID_PRODUTO=item.ID_PRODUTO
            ))

        # Só agora, com cliente/endereço/todo item validado, reserva o
        # número de verdade (ver comentário no início do método).
        numeroNF = self.proximoNumeroNF()

        for dados in retorno:
            dados.NUMERO_NF = numeroNF

        return retorno

    def montaDadosLocaisAutomatico(self, pedido, cpf: str = '') -> List[dadosNFCe]:
        """
        Monta os dados de uma NFC-e a partir de um pedido JÁ salvo no
        backend (editPedido, com .ITEMS/.PAGAMENTOS já carregados) — pro
        bot de faturamento automático (botFaturamento/). Mais simples que
        montaDadosLocaisNFe (NF-e 55): sem destinatário completo, só CPF
        opcional na nota, igual a uma NFC-e de balcão comum.
        """
        tributos = {t['ID_TRIBUTO']: t for t in self._lerCacheLocal('tributos.json')}

        # numeroNF só é reservado depois de validar o tributo de cada item
        # -- mesmo motivo de montaDadosLocais() (ver comentário lá).
        hoje = datetime.strftime(datetime.now(), '%d/%m/%Y %H:%M')

        cpfLimpo = self.utils.onlyNumbers0(cpf or pedido.CPF or '')

        formaPagto = [
            FORMAS_PAGTO_IMPRESSAO(
                DESCRICAO=item.FORMA_PAGTO,
                VALOR=self.utils.currencyFormat(item.VALOR_PAGO)
            )
            for item in pedido.PAGAMENTOS
        ]

        taxaEntrega = pedido.TAXA_ENTREGA or 0.0

        retorno = []

        for item in pedido.ITEMS:
            tributo = tributos.get(item.ID_TRIBUTO)

            if tributo is None:
                raise Exception(
                    f"Tributo {item.ID_TRIBUTO} não encontrado em "
                    "json_temp/tributos.json. Atualize esse cache antes de rodar o bot."
                )

            retorno.append(dadosNFCe(
                NUMERO_COMANDA=pedido.NUMERO_PEDIDO,
                CPF=cpfLimpo or 'ISENTO',
                IE='',
                DATA_HORA=hoje,
                NOME_CLIENTE='',
                ENDERECO='',
                BAIRRO='',
                CIDADE='',
                FORMA_PAGTO=formaPagto,
                NCM=tributo['NCM'],
                CFOP=tributo['CFOP'],
                NATUREZA_OPERACAO='VENDA DE MERCADORIA',
                CODIGO_PRODUTO='',
                PRODUTO=item.DESCRICAO_PRODUTO,
                QTDE=item.QTDE,
                PRECO=item.PRECO,
                TOTAL=item.TOTAL,
                DESCONTO=pedido.VALOR_DESCONTO or 0.0,
                TOTAL_QTDE=0,
                TOTAL_VALOR=item.TOTAL,
                TROCO=pedido.VALOR_TROCO or 0.0,
                COMENTARIOS='',
                TELEFONE='',
                ID_EMPRESA=1,
                NUMERO_NF=0,  # preenchido abaixo, só após validar todo item
                SERIE_NF=str(self._configOperacional.SERIE_NFCE),
                CNPJ_EMITENTE=self._configXml['emitCNPJ'],
                SERIAL_PROTOCOLO='',
                NOME_EMITENTE=self._configXml['emitXNome'],
                NOME_FANTASIA_EMITENTE=self._configXml['emitXFant'],
                IE_EMITENTE=self._configXml['emitIE'],
                ENDERECO_EMITENTE=self._configXml['enderXLgr'],
                BAIRRO_EMITENTE=self._configXml['enderXBairro'],
                CEP_EMITENTE=self._configXml['enderCEP'],
                CIDADE_EMITENTE=self._configXml['enderXMun'],
                UF_EMITENTE=self._configXml['enderUF'],
                CRT_EMITENTE=self._configXml['emitCRT'],
                TELEFONE_EMITENTE=self._configXml['enderFone'],
                NUMERO_ENDERECO=self._configXml['enderNro'],
                UF='',
                CEP='',
                EMAIL_CLIENTE='',
                ENDERECO_TRANSPORTE='',
                UF_TRANSPORTE='',
                IE_TRANSPORTE='',
                CNPJ_TRANSPORTE='',
                CIDADE_TRANSPORTE='',
                NOME_FANTASIA_TRANSPORTE='',
                NOME_TRANSPORTE='',
                XML='',
                CHAVE='',
                CODIGO_IBGE_EMITENTE=self._configXml['enderCMun'],
                CODIGO_IBGE_DESTINATARIO='',
                DATA_AUTORIZACAO_NFCE='',
                ASSINATURA_NFCE='',
                CST=tributo['CST'],
                ALIQ_ICMS=tributo['ALIQ_ICMS'],
                ALIQ_INTERNA_ICMS=0.0,
                MODO_BASE_CALCULO_ICMS_ST=0.0,
                IVA=0.0,
                CST_IPI='',
                ALIQ_IPI=0.0,
                CST_PIS=tributo['CST_PIS'],
                ALIQ_PIS=tributo['ALIQ_PIS'],
                CST_COFINS=tributo['CST_COFINS'],
                ALIQ_COFINS=tributo['ALIQ_COFINS'],
                CEST=tributo['CEST'],
                CBS=0.0,
                IBS=0.0,
                ISERV=0.0,
                PROTOCOLO='',
                FATURAR_TAXA_ENTREGA=1 if taxaEntrega > 0 else 0,
                pFCP=0.0,
                GERAR_DANFE=1,
                DADOS_ADICIONAIS='',
                DEVOLUCAO=False,
                CHAVE_NF_DEVOLUCAO='',
                ID_TRANSPORTE=pedido.ID_TRANSPORTE or 0,
                ID_TRIBUTO=item.ID_TRIBUTO,
                vBCSTRet=0.0,
                vICMSRet=0.0,
                pST=0.0,
                TAXA_ENTREGA=taxaEntrega,
                ID_PRODUTO=item.ID_PRODUTO
            ))

        # Só agora, com todo item validado, reserva o número de verdade
        # (ver comentário no início do método).
        numeroNF = self.proximoNumeroNF()

        for dados in retorno:
            dados.NUMERO_NF = numeroNF

        return retorno

    def _chaveDoXml(self, xmlAssinado: str) -> str:
        m = re.search(r'Id="NFe(\d{44})"', xmlAssinado or '')

        if not m:
            raise Exception('Chave de acesso não encontrada no XML assinado.')

        return m.group(1)

    def _recortaProtNFe(self, retornoCompletoStr: str, chave: str) -> str:
        # Devolve o bloco <protNFe>...</protNFe> desta chave. Se o retorno
        # só tiver protNFe de OUTRA chave, devolve o primeiro mesmo -- quem
        # valida (_validaProtocolo) acusa a divergência mostrando de quem é.
        blocos = re.findall(r'<protNFe\b.*?</protNFe>', retornoCompletoStr or '', re.S)

        for bloco in blocos:
            if chave and chave in bloco:
                return bloco

        return blocos[0] if blocos else ''

    def _validaProtocolo(self, protocoloXml: str, xmlAssinado: str, chave: str) -> None:
        # Levanta ProtocoloDivergente se o protNFe não for desta nota.
        # digVal = DigestValue da assinatura do XML que a SEFAZ recebeu --
        # bater os dois prova que foi exatamente ESTE XML o autorizado.
        if not protocoloXml:
            raise ProtocoloDivergente(f'Retorno da SEFAZ sem protNFe (chave {chave}).')

        chaveProt = self._extraiTag(protocoloXml, 'chNFe').strip()

        if chaveProt != chave:
            raise ProtocoloDivergente(
                f'Protocolo devolvido é da chave {chaveProt or "(vazia)"}, não desta nota ({chave}).'
            )

        digProt = self._extraiTag(protocoloXml, 'digVal').strip()
        digNota = self._extraiTag(xmlAssinado, 'DigestValue').strip()

        if digProt and digNota and digProt != digNota:
            raise ProtocoloDivergente(
                f'digVal do protocolo ({digProt}) não confere com a assinatura desta nota ({digNota}).',
                mesmaChave=True
            )

    def _consultaProtocoloConfirmado(self, dados: List[dadosNFCe], chave: str, xmlAssinado: str):
        # Chamado quando o retorno da autorização trouxe protocolo de outra
        # nota: pergunta à SEFAZ pela chave DESTA nota. Devolve
        # (protNFe, retornoCompletoStr) se ela confirmar a autorização deste
        # XML; senão levanta ErroComunicacaoSefaz -- a nota NÃO pode ser
        # dada como autorizada, e quem chama já trata isso (NFC-e vira
        # contingência; reenvio de contingência continua na fila; NF-e 55
        # aborta e libera o número).
        from NFe.Servicos import ServicosNFe

        try:
            with self._travaSefaz(), ServicosNFe(self._cfgServico) as servicoNFe:
                retornoConsulta = servicoNFe.NfeConsultaProtocolo(chave)
        except Exception as ex:
            self._gravaLogEnvio(dados[0].NUMERO_NF, 'erro-consulta', str(ex))
            raise ErroComunicacaoSefaz(str(ex)) from ex

        retornoStr = retornoConsulta.RetornoCompletoStr

        self._gravaLogEnvio(dados[0].NUMERO_NF, 'retorno-consulta', retornoStr)

        if self._retornoConcreto(retornoConsulta).protNFe is not None:
            try:
                self._validaProtocolo(self._recortaProtNFe(retornoStr, chave), xmlAssinado, chave)
                return self._retornoConcreto(retornoConsulta).protNFe, retornoStr
            except ProtocoloDivergente as ex:
                self._gravaLogEnvio(dados[0].NUMERO_NF, 'protocolo-divergente-consulta', f'{ex}\n\n{retornoStr}')

                if ex.mesmaChave:
                    # A SEFAZ tem OUTRO XML autorizado com esta chave --
                    # emitir em contingência reaproveitaria o número.
                    # Não dá pra resolver sozinho.
                    self.message(f'Chave {chave} autorizada na SEFAZ com conteúdo diferente — requer atenção manual.')
                    return None

        raise ErroComunicacaoSefaz(
            f'SEFAZ devolveu protocolo de outra nota e não confirmou a autorização da chave {chave}.'
        )

    def _protocoloParaResultado(self, protNFe, retornoCompletoStr: str, xmlAssinado: str) -> dict:
        # Extrai chave/protocolo/XML autorizado de um protNFe já confirmado.
        # Levanta Exception se não tiver protocolo (não autorizada) — usado
        # tanto pelo caminho antigo (emitirImprimirNFe) quanto pelo novo
        # (emitirAntesDaFila).
        #
        # Só aceita o protocolo se ele for DESTA nota (ver
        # ProtocoloDivergente / _validaProtocolo): chNFe igual à chave do
        # XML assinado e digVal igual ao DigestValue da assinatura. E só
        # cStat 100/150 conta como autorizada (110/301/302 = denegada
        # também trazem nProt).
        if not protNFe.infProt.nProt:
            raise Exception(protNFe.infProt.xMotivo or 'Nota não autorizada')

        chave = self._chaveDoXml(xmlAssinado)
        protocoloAutorizacao = self._recortaProtNFe(retornoCompletoStr, chave)

        self._validaProtocolo(protocoloAutorizacao, xmlAssinado, chave)

        cStat = self._extraiTag(protocoloAutorizacao, 'cStat').strip()

        if cStat not in ('100', '150'):
            xMotivo = self._extraiTag(protocoloAutorizacao, 'xMotivo')
            raise Exception(f'Nota não autorizada (cStat {cStat}): {xMotivo}')

        protocolo = self._extraiTag(protocoloAutorizacao, 'nProt').strip()

        xmlAutorizado = (
            f'<nfeProc versao="4.00" xmlns="http://www.portalfiscal.inf.br/nfe">'
            f'{xmlAssinado}{protocoloAutorizacao}</nfeProc>'
        )

        try:
            # .ToString explícito, não str() puro: str() do DateTimeOffset
            # do .NET vem com o offset (" -03:00") junto e depende da
            # cultura da máquina — aqui fixamos DD/MM/YYYY HH:MM sempre.
            dataAutorizacao = protNFe.infProt.dhRecbto.ToString('dd/MM/yyyy HH:mm')
        except Exception:
            dataAutorizacao = ''

        return {
            'chave': chave,
            'protocolo': protocolo,
            'xmlAutorizado': xmlAutorizado,
            'dataAutorizacao': dataAutorizacao,
        }

    def emitirAntesDaFila(self, pedidoDict: dict, itemsDict: List[dict],
                           pagamentosDict: List[dict], cpf: str) -> Optional[dict]:
        """
        Monta, assina e autoriza a NFC-e localmente, SEM depender de um
        pedido já salvo no backend. Devolve um dict com chave/protocolo/
        xmlAutorizado/numeroNF/serieNF/dataAutorizacao/qrCode em caso de
        sucesso, ou None se não autorizar (mensagem já mostrada via
        self.message — quem chama decide se aborta a venda ou não).

        Se a SEFAZ estiver fora do ar (falha de comunicação — não
        rejeição de negócio), emite em contingência offline em vez de
        abortar a venda: ver _emiteContingencia().
        """
        dados = self.montaDadosLocais(pedidoDict, itemsDict, pagamentosDict, cpf)

        return self._emiteDados(dados, imprimir=True)

    def emitirAutomatico(self, pedido, cpf: str = '') -> Optional[dict]:
        """
        Emite a NFC-e de um pedido JÁ salvo no backend (STATUS_PEDIDO=3),
        sem imprimir — usado pelo bot de faturamento automático
        (botFaturamento/), que roda como processo separado do app
        principal e não tem impressora nenhuma configurada/relevante.
        Mesmo motor de emissão de emitirAntesDaFila (mesmo tratamento de
        rejeição/duplicidade/contingência), só muda a origem dos dados
        (pedido: editPedido, já com .ITEMS/.PAGAMENTOS carregados) e que
        não imprime DANFE nenhum.
        """
        dados = self.montaDadosLocaisAutomatico(pedido, cpf)

        return self._emiteDados(dados, imprimir=False)

    def _emiteDados(self, dados: List[dadosNFCe], imprimir: bool) -> Optional[dict]:
        try:
            return self._emiteDadosInterno(dados, imprimir)
        except Exception:
            # Qualquer falha não tratada aqui dentro (schema inválido na
            # assinatura/validação, por ex.) -- limpa a reserva de número
            # antes de propagar, mesmo motivo do _limpaReservaSeNaoAutorizada
            # nos `return None` internos (ver lá).
            self._limpaReservaSeNaoAutorizada(dados[0].NUMERO_NF)
            raise

    def _emiteDadosInterno(self, dados: List[dadosNFCe], imprimir: bool) -> Optional[dict]:
        nfe, vNF = self._montaNFe(dados)

        self.message('Assinando a NF...')

        from NFe.Utils.NFe import ExtNFe

        ExtNFe.Assina(nfe, self._cfgServico, self._certificado)
        self._adicionaQrCode(nfe)

        # XML já assinado ANTES de validar -- se Valida() rejeitar (ex.:
        # espaço em branco sobrando num campo), ainda dá pra inspecionar
        # exatamente o que foi montado em vez de perder tudo com a exceção.
        xmlAssinado = ExtNFe.ObterXmlString(nfe)

        try:
            ExtNFe.Valida(nfe, self._cfgServico)
        except Exception:
            self._gravaLogEnvio(dados[0].NUMERO_NF, 'validacao-erro', xmlAssinado)
            raise

        try:
            retornoEnvio = self._enviaEAutoriza(dados, nfe, xmlAssinado)
        except ErroComunicacaoSefaz:
            return self._emiteContingencia(dados, imprimir=imprimir)

        if retornoEnvio is None:
            self._limpaReservaSeNaoAutorizada(dados[0].NUMERO_NF)
            return None

        protNFe, retornoCompletoStr = retornoEnvio

        try:
            resultado = self._protocoloParaResultado(protNFe, retornoCompletoStr, xmlAssinado)
        except Exception as ex:
            self.message(f'Nota não autorizada: {ex}')
            self._limpaReservaSeNaoAutorizada(dados[0].NUMERO_NF)
            return None

        resultado['numeroNF'] = dados[0].NUMERO_NF
        resultado['serieNF'] = dados[0].SERIE_NF
        resultado['qrCode'] = nfe.infNFeSupl.qrCode
        resultado['dadosItens'] = dados
        resultado['contingencia'] = False

        self._gravaXmlAutorizado(dados[0].NUMERO_NF, resultado['xmlAutorizado'])

        if dados[0].NUMERO_COMANDA:
            # Pedido já existe no backend com esse NUMERO_PEDIDO (bot de
            # faturamento automático — montaDadosLocaisAutomatico grava
            # ali; no fluxo de venda nova, via montaDadosLocais, isso é
            # sempre 0 e quem persiste é FilaPedidos, depois). Ninguém
            # mais vai gravar isso no backend, então grava agora.
            self._persisteAutorizacao(dados[0].NUMERO_COMANDA, resultado)

        self._ultimaChave = resultado['chave']
        self._ultimoProtocolo = resultado['protocolo']
        self._ultimaDataAutorizacao = resultado['dataAutorizacao']

        if imprimir:
            self.message('NFC-e autorizada! Imprimindo...')

            try:
                self._imprimeDanfe(dados, resultado['qrCode'])
            except Exception as ex:
                self.message(f'NFC-e autorizada, mas houve erro ao imprimir o DANFE: {ex}')
        else:
            self.message('NFC-e autorizada!')

        return resultado

    def _persisteAutorizacao(self, numeroPedido: int, resultado: dict) -> None:
        # Só usado quando o pedido já existe no backend ANTES da emissão
        # (bot de faturamento automático) — sem tela (self.cx pode ser
        # None), então não usa showAlert/objHistorico, só message()/print.
        nota = notaAutorizada(
            NUMERO_NF=resultado['numeroNF'],
            SERIE_NF=int(resultado['serieNF']) if str(resultado['serieNF']).isdigit() else 0,
            NUMERO_PEDIDO=numeroPedido,
            CHAVE_ACESSO=resultado['chave'],
            PROTOCOLO_AUTORIZACAO=resultado['protocolo'],
            XML_AUTORIZADO=resultado['xmlAutorizado'],
        )

        try:
            result = self.api.makeRequest("post", f"{self.api.url}finalizaNFCe_V2", nota.__dict__)
            confirmado = result is not None and result.status_code == 200
        except Exception:
            confirmado = False

        if not confirmado:
            # Nota JÁ autorizada pela SEFAZ de verdade (chave/protocolo
            # reais) — o backend só não confirmou agora (fora do ar, erro,
            # ou exceção de rede). Grava na fila local em vez de deixar
            # isso se perder (mesmo "PDV inquebrável" das outras filas):
            # uma thread de fundo reenvia esse mesmo POST quando o backend
            # voltar (ver Zeus/filaAtualizacaoNFCe.py).
            from Zeus.filaAtualizacaoNFCe import filaAtualizacaoNFCe
            filaAtualizacaoNFCe.salvar(nota.__dict__)

            self.message(
                f'NFC-e autorizada (pedido {numeroPedido}), mas o backend não '
                'confirmou agora -- entrou na fila e será sincronizada automaticamente.'
            )

    def _emiteContingencia(self, dados: List[dadosNFCe], imprimir: bool = True) -> Optional[dict]:
        """
        SEFAZ inacessível: monta e assina a MESMA NFC-e de novo, mas com
        tpEmis=OffLine (contingência) — a chave de acesso muda porque
        tpEmis é um dos campos que a compõe, então não dá pra reaproveitar
        o XML já assinado em modo Normal. Não tenta enviar nada agora —
        grava localmente (reserva o número, igual uma nota autorizada) e
        entra na fila de retransmissão (Zeus/filaContingenciaNFCe.py, que
        reenvia sozinha quando a SEFAZ voltar). Imprime o DANFE avisando
        que está pendente de autorização, e a venda segue normalmente.
        """
        import System
        from NFe.Utils.NFe import ExtNFe

        justificativa = 'Falha de comunicacao com o servico da SEFAZ'
        # UtcNow (não .Now) + offset fixo de Brasília: o instante UTC é
        # confiável mesmo com o fuso horário do Windows mal configurado
        # (é isso que a sincronização NTP corrige); .Now, em vez disso,
        # combina esse instante com o fuso ATUAL do SO pra "converter" pra
        # local, então herdaria o mesmo erro que _offsetBrasilia() evita
        # no dhEmi.
        dhCont = System.DateTimeOffset.UtcNow.ToOffset(_offsetBrasilia())

        self.message('SEFAZ indisponível — emitindo em contingência...')

        nfe, vNF = self._montaNFe(
            dados, contingencia=True, dhCont=dhCont, justificativa=justificativa
        )

        ExtNFe.Assina(nfe, self._cfgServico, self._certificado)
        self._adicionaQrCode(nfe)

        xmlAssinado = ExtNFe.ObterXmlString(nfe)
        chave = self.utils.onlyNumbers0(nfe.infNFe.Id) if nfe.infNFe.Id else ''

        try:
            ExtNFe.Valida(nfe, self._cfgServico)
        except Exception:
            self._gravaLogEnvio(dados[0].NUMERO_NF, 'validacao-erro', xmlAssinado)
            raise

        self._gravaLogEnvio(dados[0].NUMERO_NF, 'contingencia', xmlAssinado)

        # Reserva o número igual _gravaXmlAutorizado faria pra uma nota
        # autorizada — impede o próximo proximoNumeroNF() de reusá-lo
        # antes dessa nota ser transmitida de verdade. Quando a
        # retransmissão autorizar, o mesmo arquivo é sobrescrito com o
        # XML final (com protNFe).
        self._gravaXmlAutorizado(dados[0].NUMERO_NF, xmlAssinado)

        from Zeus.filaContingenciaNFCe import filaContingenciaNFCe
        from dataclasses import asdict

        filaContingenciaNFCe.salvar(
            numeroNF=dados[0].NUMERO_NF,
            serieNF=dados[0].SERIE_NF,
            chave=chave,
            dados=[asdict(item) for item in dados],
            dhContIso=dhCont.ToString('o'),
            justificativa=justificativa,
        )

        if dados[0].NUMERO_COMANDA:
            # Pedido já existe no backend (bot de faturamento automático)
            # — já dá pra vincular o NUMERO_PEDIDO agora, sem esperar
            # nenhuma FilaPedidos (essa só existe pro fluxo de venda nova).
            filaContingenciaNFCe.vinculaPedido(
                dados[0].NUMERO_NF, dados[0].SERIE_NF, dados[0].NUMERO_COMANDA
            )

        resultado = {
            'chave': chave,
            'protocolo': '',
            'xmlAutorizado': xmlAssinado,
            'dataAutorizacao': '',
            'numeroNF': dados[0].NUMERO_NF,
            'serieNF': dados[0].SERIE_NF,
            'qrCode': nfe.infNFeSupl.qrCode,
            'dadosItens': dados,
            'contingencia': True,
        }

        self._ultimaChave = resultado['chave']
        self._ultimoProtocolo = ''
        self._ultimaDataAutorizacao = ''

        if imprimir:
            self.message('NFC-e emitida em contingência! Imprimindo...')

            try:
                self._imprimeDanfe(dados, resultado['qrCode'], contingencia=True)
            except Exception as ex:
                self.message(f'Emitida em contingência, mas houve erro ao imprimir o DANFE: {ex}')
        else:
            self.message('NFC-e emitida em contingência!')

        return resultado

    def reenviaContingencia(self, registro: dict) -> Optional[dict]:
        """
        Reconstrói e reenvia uma NFC-e que ficou pendente em contingência
        (chamado pela fila de retransmissão, não pela venda em si). Usa o
        MESMO dhCont/justificativa gravados na hora da emissão original —
        RSA-SHA1 é determinístico, então isso remonta o XML assinado
        idêntico ao que já foi impresso pro cliente (mesma chave).
        Devolve o resultado completo (com protocolo real) se autorizar,
        None se for rejeitada de verdade, ou levanta ErroComunicacaoSefaz
        se a SEFAZ ainda estiver fora do ar (quem chama decide se
        mantém na fila).
        """
        import System
        from NFe.Utils.NFe import ExtNFe

        dados = [
            dadosNFCe(**{**item, 'FORMA_PAGTO': [
                FORMAS_PAGTO_IMPRESSAO(**fp) for fp in item['FORMA_PAGTO']
            ]})
            for item in registro['dados']
        ]

        dhCont = System.DateTimeOffset.Parse(registro['dhCont'])

        nfe, vNF = self._montaNFe(
            dados, contingencia=True, dhCont=dhCont, justificativa=registro['justificativa']
        )

        ExtNFe.Assina(nfe, self._cfgServico, self._certificado)
        self._adicionaQrCode(nfe)

        xmlAssinado = ExtNFe.ObterXmlString(nfe)

        try:
            ExtNFe.Valida(nfe, self._cfgServico)
        except Exception:
            self._gravaLogEnvio(dados[0].NUMERO_NF, 'validacao-erro', xmlAssinado)
            raise

        # Se levantar ErroComunicacaoSefaz aqui, propaga pra quem chamou
        # (a fila de contingência) — continua pendente, tenta de novo
        # depois. Não é capturada aqui de propósito.
        retornoEnvio = self._enviaEAutoriza(dados, nfe, xmlAssinado)

        if retornoEnvio is None:
            return None

        protNFe, retornoCompletoStr = retornoEnvio

        resultado = self._protocoloParaResultado(protNFe, retornoCompletoStr, xmlAssinado)
        resultado['numeroNF'] = dados[0].NUMERO_NF
        resultado['serieNF'] = dados[0].SERIE_NF

        # Sobrescreve o arquivo "reservado" gravado em _emiteContingencia
        # pelo XML final autorizado — proximoNumeroNF() já contava esse
        # número de qualquer forma, isso só atualiza o conteúdo.
        self._gravaXmlAutorizado(dados[0].NUMERO_NF, resultado['xmlAutorizado'])

        return resultado

    # ------------------------------------------------------- NF-e 55 (PJ)

    def _enviaEAutoriza(self, dados: List[dadosNFCe], nfe, xmlAssinado: str):
        # Envio + tratamento de rejeição/duplicidade — mesma lógica que
        # emitirAntesDaFila()/emitirImprimirNFe() já usam, fatorada aqui
        # pra não duplicar pra NF-e 55 sem arriscar mexer nos dois
        # caminhos de NFC-e já validados/em produção. Devolve
        # (protNFe, retornoCompletoStr) ou None (mensagem já mostrada).
        self._gravaLogEnvio(dados[0].NUMERO_NF, 'envio', xmlAssinado)

        self.message('Enviando a NF à SEFAZ...')

        from NFe.Servicos import ServicosNFe
        from NFe.Classes.Servicos.Tipos import IndicadorSincronizacao
        from System.Collections.Generic import List as NetList
        from NFe.Classes import NFe as NFeClasse

        listaNFe = NetList[NFeClasse]()
        listaNFe.Add(nfe)

        try:
            with self._travaSefaz(), ServicosNFe(self._cfgServico) as servicoNFe:
                retornoEnvio = servicoNFe.NFeAutorizacao(
                    dados[0].NUMERO_NF,
                    IndicadorSincronizacao.Sincrono,
                    listaNFe
                )
        except Exception as ex:
            self._gravaLogEnvio(dados[0].NUMERO_NF, 'erro', str(ex))
            # Não deu pra completar a chamada SOAP -- trata como SEFAZ fora
            # do ar (quem chama decide se isso vira contingência ou erro).
            raise ErroComunicacaoSefaz(str(ex)) from ex

        self._gravaLogEnvio(dados[0].NUMERO_NF, 'retorno', retornoEnvio.RetornoCompletoStr)

        motivo = (retornoEnvio.RetornoCompletoStr or '').lower()
        rejeitado = any(termo in motivo for termo in ('rejei', 'erro'))

        retornoConcreto = self._retornoConcreto(retornoEnvio)
        protNFe = retornoConcreto.protNFe
        retornoCompletoStr = retornoEnvio.RetornoCompletoStr

        chave = self.utils.onlyNumbers0(nfe.infNFe.Id) if nfe.infNFe.Id else ''

        if not rejeitado and protNFe is not None:
            try:
                self._validaProtocolo(
                    self._recortaProtNFe(retornoCompletoStr, chave), xmlAssinado, chave
                )
            except ProtocoloDivergente as ex:
                # Ver ProtocoloDivergente: o retorno trouxe o protocolo de
                # outra nota. Não grava nada como autorizado -- confirma
                # pela chave desta nota antes.
                self._gravaLogEnvio(
                    dados[0].NUMERO_NF, 'protocolo-divergente', f'{ex}\n\n{retornoCompletoStr}'
                )
                self.message(f'SEFAZ devolveu protocolo de outra nota — consultando a chave {chave}...')

                return self._consultaProtocoloConfirmado(dados, chave, xmlAssinado)

            return protNFe, retornoCompletoStr

        if 'duplicidade' not in motivo and 'comunicacao' not in motivo:
            xMotivo = self._extraiTag(retornoCompletoStr, 'xMotivo')
            self.message(f'Nota rejeitada: {xMotivo}')
            return None

        try:
            with self._travaSefaz(), ServicosNFe(self._cfgServico) as servicoNFe:
                retornoConsulta = servicoNFe.NfeConsultaProtocolo(chave)
        except Exception as ex:
            self._gravaLogEnvio(dados[0].NUMERO_NF, 'erro-consulta', str(ex))
            raise ErroComunicacaoSefaz(str(ex)) from ex

        self._gravaLogEnvio(
            dados[0].NUMERO_NF, 'retorno-consulta', retornoConsulta.RetornoCompletoStr
        )

        retornoConsultaConcreto = self._retornoConcreto(retornoConsulta)

        if retornoConsultaConcreto.protNFe is None:
            self.message(f'Nota não consta na base: {retornoConsultaConcreto.xMotivo}')
            return None

        return retornoConsultaConcreto.protNFe, retornoConsulta.RetornoCompletoStr

    def emitirNFe55(self, pedido, cliente, endereco) -> Optional[dict]:
        """
        Monta, assina, valida e envia uma NF-e modelo 55 (venda pra pessoa
        jurídica identificada) a partir de um pedido já salvo + o cadastro
        completo do cliente (destinatário). Diferente da NFC-e: sem QR
        Code (não existe em NF-e 55) e, ao autorizar, gera o DANFE formal
        em PDF (Zeus/danfeNFe55Lib.py, via BrazilFiscalReport) em vez do
        recibo térmico.

        Não grava nada em tb_pedido_nfe — essa tabela é assistida pelo app
        C# só pra NFC-e (PROCESSADO), reaproveitá-la aqui poderia disparar
        aquele processo à toa.

        Devolve um dict (chave/protocolo/xmlAutorizado/numeroNF/serieNF/
        dataAutorizacao/caminhoPdf) ou None se não autorizar (mensagem já
        mostrada via self.message).
        """
        dados = self.montaDadosLocaisNFe(pedido, cliente, endereco)

        try:
            return self._emitirNFe55Interno(dados, pedido)
        except Exception:
            # Qualquer falha não tratada aqui dentro (schema inválido na
            # assinatura/validação, por ex.) -- limpa a reserva de número
            # antes de propagar (ver _limpaReservaSeNaoAutorizada).
            self._limpaReservaSeNaoAutorizada(dados[0].NUMERO_NF)
            raise

    def _emitirNFe55Interno(self, dados: List[dadosNFCe], pedido) -> Optional[dict]:
        nfe, vNF = self._montaNFe(dados)

        self.message('Assinando a NF-e...')

        from NFe.Utils.NFe import ExtNFe

        ExtNFe.Assina(nfe, self._cfgServico, self._certificado)

        xmlAssinado = ExtNFe.ObterXmlString(nfe)

        try:
            ExtNFe.Valida(nfe, self._cfgServico)
        except Exception:
            self._gravaLogEnvio(dados[0].NUMERO_NF, 'validacao-erro', xmlAssinado)
            raise

        try:
            retornoEnvio = self._enviaEAutoriza(dados, nfe, xmlAssinado)
        except ErroComunicacaoSefaz as ex:
            # NF-e 55 não tem contingência (só pedida pra NFC-e/modelo 65 —
            # ver _emiteContingencia) — aqui só reporta e aborta, como já
            # era antes de _enviaEAutoriza existir.
            self.message(f'Erro ao enviar a NF: {ex}')
            self._limpaReservaSeNaoAutorizada(dados[0].NUMERO_NF)
            return None

        if retornoEnvio is None:
            self._limpaReservaSeNaoAutorizada(dados[0].NUMERO_NF)
            return None

        protNFe, retornoCompletoStr = retornoEnvio

        try:
            resultado = self._protocoloParaResultado(protNFe, retornoCompletoStr, xmlAssinado)
        except Exception as ex:
            self.message(f'Nota não autorizada: {ex}')
            self._limpaReservaSeNaoAutorizada(dados[0].NUMERO_NF)
            return None

        resultado['numeroNF'] = dados[0].NUMERO_NF
        resultado['serieNF'] = dados[0].SERIE_NF
        resultado['dadosItens'] = dados

        self._gravaXmlAutorizado(dados[0].NUMERO_NF, resultado['xmlAutorizado'])

        # Único jeito de achar essa NF-e de novo pelo NUMERO_PEDIDO (ex.:
        # pra cancelar) — não é gravada em tb_pedido_nfe (ver docstring).
        self._gravaIndiceNFe55(pedido.NUMERO_PEDIDO, {
            'numeroNF': dados[0].NUMERO_NF,
            'serieNF': dados[0].SERIE_NF,
            'chave': resultado['chave'],
            'protocolo': resultado['protocolo'],
        })

        self.message('NF-e autorizada! Gerando o DANFE...')

        try:
            from Zeus.danfeNFe55Lib import geraDanfeNFe55

            caminhoPdf = os.path.join(
                _ZEUS_DIR, 'XMLs', 'pdf',
                f"NFe_{dados[0].SERIE_NF}_{dados[0].NUMERO_NF:09d}.pdf"
            )

            geraDanfeNFe55(resultado['xmlAutorizado'], caminhoPdf)

            resultado['caminhoPdf'] = caminhoPdf
        except Exception as ex:
            self.message(f'NF-e autorizada, mas houve erro ao gerar o DANFE: {ex}')
            resultado['caminhoPdf'] = None

        return resultado

    # ------------------------------------------------------------- envio

    def emitirImprimirNFe(self):
        dados = self.getDadosNFCe(self.numeroPedido)

        if not dados:
            return

        if len(dados[0].XML) > 0:
            self.message('Nota já autorizada (verifique o histórico).')

            try:
                self.cx.objHistorico.resumeIconNFCe(True)
            except Exception:
                pass

            return

        nfe, vNF = self._montaNFe(dados)

        self.message('Assinando a NF...')

        from NFe.Utils.NFe import ExtNFe

        ExtNFe.Assina(nfe, self._cfgServico, self._certificado)
        self._adicionaQrCode(nfe)

        xmlAssinado = ExtNFe.ObterXmlString(nfe)

        try:
            ExtNFe.Valida(nfe, self._cfgServico)
        except Exception:
            self._gravaLogEnvio(dados[0].NUMERO_NF, 'validacao-erro', xmlAssinado)
            raise

        self._gravaLogEnvio(dados[0].NUMERO_NF, 'envio', xmlAssinado)

        self.message('Enviando a NF à SEFAZ...')

        from NFe.Servicos import ServicosNFe
        from NFe.Classes.Servicos.Tipos import IndicadorSincronizacao
        from System.Collections.Generic import List as NetList
        from NFe.Classes import NFe as NFeClasse

        listaNFe = NetList[NFeClasse]()
        listaNFe.Add(nfe)

        try:
            with self._travaSefaz(), ServicosNFe(self._cfgServico) as servicoNFe:
                retornoEnvio = servicoNFe.NFeAutorizacao(
                    dados[0].NUMERO_NF,
                    IndicadorSincronizacao.Sincrono,
                    listaNFe
                )
        except Exception as ex:
            self.message(f'Erro ao enviar a NF: {ex}')
            self._gravaLogEnvio(dados[0].NUMERO_NF, 'erro', str(ex))
            return

        self._gravaLogEnvio(dados[0].NUMERO_NF, 'retorno', retornoEnvio.RetornoCompletoStr)

        motivo = (retornoEnvio.RetornoCompletoStr or '').lower()
        rejeitado = any(termo in motivo for termo in ('rejei', 'erro'))

        protNFeEnvio = self._retornoConcreto(retornoEnvio).protNFe

        if rejeitado or protNFeEnvio is None:
            if 'duplicidade' in motivo or 'comunicacao' in motivo:
                autorizado = self._trataDuplicidade(nfe, xmlAssinado, dados[0])
            else:
                xMotivo = self._extraiTag(retornoEnvio.RetornoCompletoStr, 'xMotivo')
                self.message(f'Nota rejeitada: {xMotivo}')

                try:
                    self.cx.objHistorico.resumeIconNFCe(False)
                except Exception:
                    pass

                return
        else:
            autorizado = self._finalizaAutorizacao(
                dados[0], xmlAssinado, protNFeEnvio,
                retornoEnvio.RetornoCompletoStr
            )

        if not autorizado:
            return

        self.message('Nota autorizada! Imprimindo...')

        try:
            self._imprimeDanfe(dados, nfe.infNFeSupl.qrCode)
        except Exception as ex:
            self.message(f'Nota autorizada, mas houve erro ao imprimir o DANFE: {ex}')

        try:
            self.cx.objHistorico.resumeIconNFCe(True)
            self.cx.objHistorico.atualizaPedidos()
        except Exception:
            pass

    def _imprimeDanfe(self, dados: List[dadosNFCe], qrCodeUrl: str, contingencia: bool = False):
        from Zeus.danfeNFCePrint import danfeNFCePrint

        recibo = danfeNFCePrint(
            impressora=self._configOperacional.IMPRESSORA,
            dados=dados,
            chave=self._ultimaChave,
            protocolo=self._ultimoProtocolo,
            dataAutorizacao=self._ultimaDataAutorizacao,
            qrCodeUrl=qrCodeUrl,
            contingencia=contingencia
        )

        recibo.imprime()

    def gerarPdfHistorico(self, numeroPedido: int) -> Optional[str]:
        # Gera o PDF do DANFE de uma NFC-e JÁ autorizada, pro histórico —
        # diferente de emitirImprimirNFe()/emitirAntesDaFila(), não emite
        # nada, só reconstrói o mesmo recibo (mesmo desenho de
        # danfeNFCePrint) a partir do que já está gravado (XML/chave/
        # protocolo), usando a impressora virtual 'Microsoft Print to PDF'
        # em vez da impressora térmica.
        dados = self.getDadosNFCe(numeroPedido)

        if not dados or not dados[0].XML or not dados[0].CHAVE:
            self.message('Nota não autorizada para esse pedido — nada para gerar.')
            return None

        rec = dados[0]

        qrCodeUrl = self._extraiTag(rec.XML, 'qrCode')
        qrCodeUrl = qrCodeUrl.replace('<![CDATA[', '').replace(']]>', '').strip()

        dhRecbto = self._extraiTag(rec.XML, 'dhRecbto')
        dataAutorizacao = (
            self._formataDataAutorizacao(dhRecbto) if dhRecbto
            else rec.DATA_AUTORIZACAO_NFCE
        )

        from Zeus.danfeNFCePrint import danfeNFCePrint

        recibo = danfeNFCePrint(
            impressora=self._configOperacional.IMPRESSORA,
            dados=dados,
            chave=rec.CHAVE,
            protocolo=rec.PROTOCOLO,
            dataAutorizacao=dataAutorizacao,
            qrCodeUrl=qrCodeUrl
        )

        numeroNF = int(rec.NUMERO_NF) if str(rec.NUMERO_NF).isdigit() else 0

        caminho = os.path.join(
            _ZEUS_DIR, 'XMLs', 'pdf', f'NFCe_{rec.SERIE_NF}_{numeroNF:09d}.pdf'
        )

        try:
            recibo.salvaPDF(caminho)
        except Exception as ex:
            self.message(f'Erro ao gerar o PDF do DANFE: {ex}')
            return None

        return caminho

    def _formataDataAutorizacao(self, dhRecbto: str) -> str:
        try:
            return datetime.fromisoformat(dhRecbto).strftime('%d/%m/%Y %H:%M')
        except Exception:
            return dhRecbto

    def _retornoConcreto(self, respostaServico):
        # RetornoNFeAutorizacao/RetornoNfeConsultaProtocolo/
        # RetornoRecepcaoEvento herdam de RetornoBasico, que também declara
        # uma propriedade "Retorno" — só que tipada como a interface
        # genérica IRetornoServico (sem nenhum membro). A classe concreta
        # esconde essa propriedade com "new", trocando pelo tipo de
        # verdade (retEnviNFe/retConsSitNFe/retEnvEvento, com protNFe/
        # xMotivo etc). O pythonnet, ao resolver ".Retorno" dinamicamente,
        # pega a versão da classe base (inútil) em vez da escondida —
        # confirmado: dava "IRetornoServico' object has no attribute
        # 'protNFe'". Busca via reflection, só nos membros DECLARADOS na
        # classe concreta, pra pegar a certa.
        import System

        tipo = respostaServico.GetType()
        flags = (
            System.Reflection.BindingFlags.Public
            | System.Reflection.BindingFlags.Instance
            | System.Reflection.BindingFlags.DeclaredOnly
        )

        propriedade = tipo.GetProperty('Retorno', flags)

        if propriedade is None:
            return respostaServico.Retorno

        return propriedade.GetValue(respostaServico, None)

    def _extraiTag(self, texto: str, tag: str) -> str:
        try:
            abre = f'<{tag}>'
            fecha = f'</{tag}>'
            trecho = texto[texto.lower().index(abre.lower()) + len(abre):]
            return trecho[0: trecho.lower().index(fecha.lower())]
        except Exception:
            return ''

    def _trataDuplicidade(self, nfe, xmlAssinado: str, dados: dadosNFCe) -> bool:
        from NFe.Servicos import ServicosNFe

        chave = self.utils.onlyNumbers0(nfe.infNFe.Id) if nfe.infNFe.Id else ''

        try:
            with self._travaSefaz(), ServicosNFe(self._cfgServico) as servicoNFe:
                retornoConsulta = servicoNFe.NfeConsultaProtocolo(chave)
        except Exception as ex:
            self.message(f'Erro ao consultar duplicidade: {ex}')
            return False

        retornoConsultaConcreto = self._retornoConcreto(retornoConsulta)

        if retornoConsultaConcreto.protNFe is None:
            self.message(f'Nota não consta na base: {retornoConsultaConcreto.xMotivo}')
            return False

        return self._finalizaAutorizacao(
            dados, xmlAssinado, retornoConsultaConcreto.protNFe,
            retornoConsulta.RetornoCompletoStr
        )

    def _finalizaAutorizacao(self, dados: dadosNFCe, xmlAssinado: str, protNFe,
                              retornoCompletoStr: str) -> bool:
        try:
            resultado = self._protocoloParaResultado(protNFe, retornoCompletoStr, xmlAssinado)
        except Exception as ex:
            self.message(f'Nota não autorizada: {ex}')
            return False

        nota = notaAutorizada(
            NUMERO_NF=dados.NUMERO_NF,
            SERIE_NF=int(dados.SERIE_NF) if str(dados.SERIE_NF).isdigit() else self._configOperacional.SERIE_NFCE,
            NUMERO_PEDIDO=self.numeroPedido,
            CHAVE_ACESSO=resultado['chave'],
            PROTOCOLO_AUTORIZACAO=resultado['protocolo'],
            XML_AUTORIZADO=resultado['xmlAutorizado']
        )

        self._atualizaBase(nota)

        # Guardados pra impressão do DANFE logo em seguida (emitirImprimirNFe).
        self._ultimaChave = resultado['chave']
        self._ultimoProtocolo = resultado['protocolo']
        self._ultimaDataAutorizacao = resultado['dataAutorizacao']

        return True

    def _atualizaBase(self, nota: notaAutorizada):
        try:
            result = self.api.makeRequest(
                "post",
                f"{self.api.url}finalizaNFCe_V2",
                nota.__dict__
            )
            confirmado = result is not None and result.status_code == 200
        except Exception:
            confirmado = False

        if not confirmado:
            # Nota JÁ autorizada pela SEFAZ de verdade (chave/protocolo
            # reais) — o backend só não confirmou agora (fora do ar, erro,
            # ou exceção de rede). Grava na fila local em vez de só avisar
            # e deixar isso se perder (mesmo "PDV inquebrável" das outras
            # filas): uma thread de fundo reenvia esse mesmo POST quando o
            # backend voltar (ver Zeus/filaAtualizacaoNFCe.py).
            from Zeus.filaAtualizacaoNFCe import filaAtualizacaoNFCe
            filaAtualizacaoNFCe.salvar(nota.__dict__)

            self.message(
                'Nota autorizada pela SEFAZ, mas o backend não confirmou agora -- '
                'entrou na fila e será sincronizada automaticamente.'
            )

    # --------------------------------------------------------- cancelamento

    def _caminhoIndiceNFe55(self) -> str:
        # NF-e 55 não grava nada em tb_pedido_nfe (de propósito — ver
        # emitirNFe55), então getDadosNFCe() nunca encontra uma NF-e 55.
        # Esse índice local (pedido -> chave/protocolo/numeroNF) é a única
        # forma de localizar uma NF-e 55 autorizada pra poder cancelar.
        return os.path.join(self._pastaXmlsAutorizados(), 'indice_nfe55.json')

    def _lerIndiceNFe55(self) -> dict:
        caminho = self._caminhoIndiceNFe55()

        if not os.path.exists(caminho):
            return {}

        try:
            with open(caminho, 'r', encoding='utf-8') as fi:
                return json.loads(fi.read())
        except Exception:
            return {}

    def _gravaIndiceNFe55(self, numeroPedido: int, registro: dict):
        indice = self._lerIndiceNFe55()
        indice[str(numeroPedido)] = registro

        with open(self._caminhoIndiceNFe55(), 'w', encoding='utf-8') as fi:
            fi.write(json.dumps(indice, ensure_ascii=False, indent=2))

    def _buscaIndiceNFe55(self, numeroPedido: int) -> Optional[dict]:
        return self._lerIndiceNFe55().get(str(numeroPedido))

    def _removeIndiceNFe55(self, numeroPedido: int):
        indice = self._lerIndiceNFe55()

        if str(numeroPedido) in indice:
            del indice[str(numeroPedido)]

            with open(self._caminhoIndiceNFe55(), 'w', encoding='utf-8') as fi:
                fi.write(json.dumps(indice, ensure_ascii=False, indent=2))

    def cancelarNFCe(self) -> str:
        # Mesma justificativa fixa que o motor ACBr já usa hoje
        # (fill_INI_Cancelamento em NFCe/emissaoNFCe.py) — mantém paridade
        # de comportamento entre os dois motores.
        JUSTIFICATIVA = 'Erro ao anotar o pedido'

        # NF-e 55 (venda pra PJ) resolve chave/protocolo pelo índice local
        # (self.modelo é decidido por quem instanciou); NFC-e (65) resolve
        # do jeito de sempre, via tb_pedido_nfe/getDadosNFCe. Devolve None
        # sem tentar nada na SEFAZ quando não há nota autorizada nesse
        # modelo pra esse pedido — quem chama decide se tenta o outro modelo.
        if self.modelo == 55:
            registro = self._buscaIndiceNFe55(self.numeroPedido)

            if registro is None:
                return None

            numeroNF = registro['numeroNF']
            chave = registro['chave']
            protocolo = registro['protocolo']
            cnpjEmitente = self.utils.onlyNumbers0(self._configXml['emitCNPJ'])
        else:
            dados = self.getDadosNFCe(self.numeroPedido)

            if not dados or len(dados[0].XML) == 0:
                return None

            rec = dados[0]

            if not rec.CHAVE or not rec.PROTOCOLO:
                mensagem = 'Nota sem chave/protocolo de autorização — não é possível cancelar.'
                self.message(mensagem)
                return mensagem

            numeroNF = rec.NUMERO_NF
            chave = rec.CHAVE
            protocolo = rec.PROTOCOLO
            cnpjEmitente = self.utils.onlyNumbers0(rec.CNPJ_EMITENTE)

        from NFe.Servicos import ServicosNFe

        try:
            with self._travaSefaz(), ServicosNFe(self._cfgServico) as servicoNFe:
                retorno = servicoNFe.RecepcaoEventoCancelamento(
                    numeroNF,
                    1,
                    protocolo,
                    chave,
                    JUSTIFICATIVA,
                    cnpjEmitente,
                    None
                )
        except Exception as ex:
            mensagem = f'Erro ao cancelar a NF: {ex}'
            self.message(mensagem)
            self._gravaLogEnvio(numeroNF, 'cancelamento-erro', str(ex))
            return mensagem

        self._gravaLogEnvio(numeroNF, 'cancelamento-retorno', retorno.RetornoCompletoStr)

        retornoConcreto = self._retornoConcreto(retorno)

        try:
            infEvento = retornoConcreto.retEvento[0].infEvento
        except Exception:
            mensagem = retornoConcreto.xMotivo or 'Erro desconhecido ao cancelar a NF.'
            self.message(mensagem)
            return mensagem

        sucesso = infEvento.cStat in (135, 155)  # 135=homologado, 155=já cancelado
        mensagem = infEvento.xMotivo

        self.message(f'Cancelamento: {mensagem}')

        if sucesso and self.modelo == 55:
            self._removeIndiceNFe55(self.numeroPedido)

        try:
            self.cx.objHistorico.resumeIconNFCe(not sucesso)
            self.cx.objHistorico.atualizaPedidos()
        except Exception:
            pass

        return mensagem

    def codificarSenha(self, senha: str) -> str:
        # Esse método existe pra manter a mesma interface de NFCe (ACBrLib);
        # o Zeus não precisa codificar senha nenhuma pra guardar em config,
        # então só devolve o valor recebido.
        return senha
