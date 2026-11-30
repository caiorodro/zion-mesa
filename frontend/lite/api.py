"""Cliente de backend da interface lite do Zion Mesas. Chama exatamente
os mesmos endpoints que views/mesa.py e views/caixa.py já usam --
nenhuma rota nova, nenhuma regra de negócio nova. Só junta as chamadas
num lugar só, sem a UI em volta, pra ficar fácil conferir endpoint por
endpoint que bate com o app antigo.

Toda falha (sem resposta ou status != 200) vira Exception com a mensagem
do servidor -- quem chama decide como mostrar.
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from base.server import zionAPI
from base.utils import utils
from api.caixa import caixa as apiCaixa

from models.Cliente_Endereco_Transporte import Cliente_Endereco_Transporte
from models.aberturaCaixa import aberturaCaixa
from models.comboCliente import comboCliente
from models.comboEndereco import comboEndereco
from models.comboProduto import comboProduto
from models.comboTransporte import comboTransporte
from models.conclusaoPagamento import conclusaoPagamento
from models.consumoPedido import consumoPedido
from models.dadosFechamento import dadosFechamento
from models.dadosPedido import dadosPedido
from models.editPedido import editPedido, editItemPedido, editPedidoPagamento
from models.emissaoNFCe import emissaoNFCe
from models.fechamentoCaixa import fechamentoCaixa as fCX
from models.filtroCAIXA import filtroCAIXA
from models.filtroCliente import filtroCliente
from models.filtroEndereco import filtroEndereco
from models.filtroFormaPagto import filtroFormaPagto
from models.filtroFormasPagtoCaixa import filtroFormasPagtoCaixa
from models.filtroIDPagamento import filtroIDPagamento
from models.filtroMesa import filtroMesa
from models.filtroNumeroPedido import filtroNumeroPedido
from models.filtroPedido import filtroPedido
from models.filtroProduto import filtroProduto
from models.filtroTransporte import filtroTransporte
from models.fiscalCliente import fiscalCliente
from models.itemPedido import itemPedido
from models.itemTributo import itemTributo
from models.itemsNFe import itemsNFe
from models.itensCozinha import itensCozinha
from models.itensSelecionados import itensSelecionados
from models.listaDeCaixa import listaDeCaixa
from models.listaDeMesa import listaDeMesa
from models.listaDePagamentos import listaDePagamentos
from models.listaDeTributo import listaDeTributo
from models.listaDeUsuario import listaDeUsuario
from models.listaFormaPagto import listaFormaPagto
from models.novaMesa import novaMesa
from models.nsu import nsu
from models.numeroItemPedido import numeroItemPedido
from models.pagamentoPedido import pagamentoPedido
from models.pedidoCaixa import pedidoCaixa
from models.preConta import preConta
from models.TOTAL_PEDIDO import TOTAL_PEDIDO
from models.totaisPorFormaPagto import totaisPorFormaPagto
from models.ultimosCaixas import ultimosCaixas


class LiteAPI:
    def __init__(self):
        self.api = zionAPI()
        self.cx = apiCaixa()

    def recarregar(self):
        """Relê cfg/prefServer.json -- usado depois de Reconfig achar o
        servidor em outro IP."""
        self.api = zionAPI()
        self.cx = apiCaixa()

    def _req(self, method: str, rota: str, payload=None):
        result = self.api.makeRequest(method, f'{self.api.url}{rota}', payload)

        if result is None:
            raise Exception(f'Sem resposta do servidor {self.api.url}')

        if result.status_code != 200:
            # Rotas que levantam HTTPException devolvem {"detail": "..."} --
            # mostra só a mensagem.
            try:
                detalhe = result.json().get('detail')
            except Exception:
                detalhe = None

            raise Exception(detalhe if isinstance(detalhe, str) else (result.text or f'Erro {result.status_code} em {rota}'))

        return result

    def conexaoOk(self) -> bool:
        return self.api.makeConnectionTest()

    # -- salão ---------------------------------------------------------

    def listaMesas(self, filtro: str = '') -> List[listaDeMesa]:
        r = self._req('get', 'listaMesas', filtroMesa(FILTRO=filtro or '').__dict__)
        return [listaDeMesa(**item) for item in (r.json() or [])]

    def listaUltimosCaixas(self) -> List[ultimosCaixas]:
        r = self._req('get', 'listaUltimosCaixas')
        return [ultimosCaixas(**item) for item in (r.json() or [])]

    def alteraCaixaDoPedido(self, numero_pedido: int, id_caixa: int):
        self._req('post', 'alteraCaixaDoPedido',
                  pedidoCaixa(NUMERO_PEDIDO=numero_pedido, ID_CAIXA=id_caixa).__dict__)

    def abreNovaMesa(self, mesa: int, nome: str):
        self._req('post', 'abreNovaMesa', novaMesa(MESA=mesa, NOME_MESA=nome or '', NUMERO_PEDIDO=0).__dict__)

    def cancelaAberturaMesa(self, mesa: int):
        self._req('post', 'cancelaAberturaMesa', filtroMesa(FILTRO=str(mesa)).__dict__)

    def abreConsumoMesa(self, mesa: int, id_caixa: int, percentual_servico: float) -> listaDeMesa:
        dados = consumoPedido(
            NUMERO_PEDIDO=0,
            NUMERO_MESA=mesa,
            DATA_HORA=datetime.strftime(datetime.now(), '%d/%m/%Y %H:%M'),
            ID_CLIENTE=0,
            NOME_CLIENTE='',
            ENDERECO_CLIENTE='',
            BAIRRO_CLIENTE='',
            TELEFONE_CLIENTE='',
            ID_ENDERECO=0,
            ORIGEM='Mesa',
            STATUS_PEDIDO=3,
            ID_CAIXA=id_caixa,
            PERCENTUAL_SERVICO=percentual_servico,
        )

        r = self._req('post', 'abreConsumoMesa', dados.__dict__)
        return listaDeMesa(**r.json())

    def registraPreConta(self, numero_pedido: int, adicional: float, desconto: float):
        """Grava adicional/desconto como imprimePreConta, sem acionar a
        impressão do serviço Zion PDV -- a lite imprime localmente."""
        self._req('post', 'registraPreConta',
                  preConta(NUMERO_PEDIDO=numero_pedido, ADICIONAL=adicional, DESCONTO=desconto).__dict__)

    def nomeEmpresa(self) -> str:
        try:
            lista = self._req('get', 'listaEmpresa').json() or []
            return (lista[0].get('NOME_FANTASIA') or '') if lista else ''
        except Exception:
            return ''

    def getItensImpressaoCozinha(self, numero_pedido: int) -> List[itensCozinha]:
        r = self._req('get', 'getItensImpressaoCozinha', filtroNumeroPedido(NUMERO_PEDIDO=numero_pedido).__dict__)
        return [itensCozinha(**item) for item in (r.json() or [])]

    def registraEnvioCozinha(self, ids: List[int], numero_pedido: int, adicional: float, desconto: float):
        """Mesmo payload de enviaPedidoCozinha; grava o envio sem acionar a
        impressão do serviço Zion PDV -- a lite imprime localmente."""
        self._req(
            'post', 'registraEnvioCozinha',
            itensSelecionados(
                IDs=ids,
                PRE_CONTA=preConta(NUMERO_PEDIDO=numero_pedido, ADICIONAL=adicional, DESCONTO=desconto).__dict__,
            ).__dict__,
        )

    # -- pedido ----------------------------------------------------------

    def getPedido(self, numero_pedido: int) -> editPedido:
        r = self._req('get', 'getPedido', filtroPedido(FILTRO=str(numero_pedido), ORIGEM='', STATUS=[]).__dict__)
        pedido = editPedido(**r.json())
        pedido.ITEMS = [editItemPedido(**item) for item in pedido.ITEMS]
        pedido.PAGAMENTOS = [editPedidoPagamento(**item) for item in pedido.PAGAMENTOS]
        return pedido

    def getDadosClienteEnderecoTransporte(self, pedido: editPedido) -> Cliente_Endereco_Transporte:
        dados = Cliente_Endereco_Transporte(
            ID_CLIENTE=pedido.ID_CLIENTE,
            NOME_CLIENTE='',
            ID_ENDERECO=pedido.ID_ENDERECO,
            ENDERECO='',
            ID_TRANSPORTE=pedido.ID_TRANSPORTE,
            NOME_TRANSPORTE='',
        )

        r = self._req('get', 'get_Dados_Cliente_Endereco_Transporte', dados.__dict__)
        return Cliente_Endereco_Transporte(**r.json())

    def getListaDeProdutos(self) -> Tuple[List[comboProduto], Dict[int, float]]:
        """Produtos pra busca + preço de balcão por ID (mesmo cálculo de
        historicoPedido.get_Lista_de_Produtos)."""
        r = self._req('get', 'get_Lista_de_Produtos')

        produtos, precos = [], {}

        for item in (r.json() or []):
            try:
                id_produto = int(item.get('ID_PRODUTO', 0))
            except Exception:
                id_produto = 0

            try:
                precos[id_produto] = round(utils.toFloat(item.get('PRECO_BALCAO', 0.00)), 2)
            except Exception:
                precos[id_produto] = 0.00

            produtos.append(
                comboProduto(
                    ID_PRODUTO=id_produto,
                    CODIGO_PRODUTO=str(item.get('CODIGO_PRODUTO', '')),
                    CODIGO_EAN=str(item.get('CODIGO_EAN', '')),
                    DESCRICAO_PRODUTO=str(item.get('DESCRICAO_PRODUTO', '')),
                )
            )

        return produtos, precos

    def getPrecoProduto(self, id_produto: int) -> Optional[float]:
        """Preço atualizado do produto -- None quando o servidor não
        responde algo utilizável (aí vale o preço da lista)."""
        try:
            r = self._req('get', 'getPrecoProduto', filtroProduto(ID_PRODUTO=id_produto).__dict__)
            data = r.json()

            if isinstance(data, list) and data and isinstance(data[0], dict):
                d = json.loads(data[0]['message'])
                return round(utils.toFloat(d['PRECO_BALCAO']), 2)

            return round(utils.toFloat(data), 2)
        except Exception:
            return None

    def addItem(self, numero_pedido: int, id_produto: int, qtde: int, preco_unitario: float):
        rec = itemPedido(
            NUMERO_ITEM=0,
            NUMERO_PEDIDO=numero_pedido,
            ID_PRODUTO=id_produto,
            CODIGO_PRODUTO='',
            QTDE=qtde,
            PRECO_UNITARIO=preco_unitario,
            VALOR_TOTAL=round(preco_unitario * qtde, 2),
            ID_TRIBUTO=0,
            OBS_ITEM='',
            ID_ITEM_LOCAL=0,
            ID_TERMINAL=0,
        )

        self._req('post', 'addItem', rec.__dict__)

    def deletaItemPedido(self, numero_item: int):
        self._req('post', 'deletaItemPedido', numeroItemPedido(NUMERO_ITEM=numero_item).__dict__)

    def buscaCliente(self, filtro: str) -> List[comboCliente]:
        r = self._req('get', 'buscaCliente', filtroCliente(FILTRO=filtro).__dict__)
        return [comboCliente(**item) for item in (r.json() or [])]

    def buscaEndereco(self, id_cliente: int, filtro: str = '') -> List[comboEndereco]:
        r = self._req('get', 'buscaEndereco', filtroEndereco(ID_CLIENTE=id_cliente, FILTRO=filtro or '').__dict__)
        return [comboEndereco(**item) for item in (r.json() or [])]

    def buscaTransporte(self, filtro: str) -> List[comboTransporte]:
        r = self._req('get', 'buscaTransporte', filtroTransporte(FILTRO=filtro).__dict__)
        return [comboTransporte(**item) for item in (r.json() or [])]

    def savePedido(self, dados: dadosPedido):
        self._req('post', 'savePedido', dados.__dict__)

    def getTotalPedido(self, numero_pedido: int) -> TOTAL_PEDIDO:
        r = self._req('get', 'getTotalPedido', filtroNumeroPedido(NUMERO_PEDIDO=numero_pedido).__dict__)
        return TOTAL_PEDIDO(**r.json())

    # -- pagamento -------------------------------------------------------

    def listaFormaPagto(self) -> List[listaFormaPagto]:
        return self.cx.listFormaPagto(filtroFormaPagto(NOME=''))

    def listaPagamentos(self, numero_pedido: int) -> List[pagamentoPedido]:
        r = self._req('get', 'listaPagamentos', filtroNumeroPedido(NUMERO_PEDIDO=numero_pedido).__dict__)
        return [pagamentoPedido(**item) for item in (r.json() or [])]

    def addItemPagamento(self, rec: pagamentoPedido):
        self._req('post', 'addItemPagamento', rec.__dict__)

    def deleteItemPagamento(self, id_pagamento: int):
        self._req('post', 'deleteItemPagamento', filtroIDPagamento(ID_PAGAMENTO=id_pagamento).__dict__)

    def concluiPagamento(self, numero_pedido: int, impressao: bool, numero_impressora: int):
        # FISCAL sempre False -- mesma razão de historicoPedido.concluiPagamentos:
        # com True o backend grava tb_pedido_nfe PROCESSADO=1 e o app C#
        # tenta emitir por conta própria, brigando com a emissão via Zeus.
        self._req(
            'post', 'concluiPagamento',
            conclusaoPagamento(
                NUMERO_PEDIDO=numero_pedido,
                IMPRESSAO=bool(impressao),
                FISCAL=False,
                NUMERO_IMPRESSORA=int(numero_impressora),
            ).__dict__,
        )

    # -- fiscal ----------------------------------------------------------

    def getFiscalCliente(self, numero_pedido: int) -> fiscalCliente:
        r = self._req('get', 'getFiscalCliente', filtroNumeroPedido(NUMERO_PEDIDO=numero_pedido).__dict__)
        return fiscalCliente(**r.json())

    def atualizaCpfNFCe(self, numero_pedido: int, cpf: str):
        self._req('post', 'atualizaCpfNFCe', emissaoNFCe(NUMERO_PEDIDO=numero_pedido, CPF=cpf).__dict__)

    def getCupomFiscal(self, numero_pedido: int) -> str:
        r = self._req('get', 'getCupomFiscal', filtroPedido(FILTRO=str(numero_pedido), ORIGEM='', STATUS=[]).__dict__)
        return r.text

    def listTributo(self) -> List[listaDeTributo]:
        return asyncio.run(self.cx.listTributo())

    def listItensParaNFe(self, numero_pedido: int) -> List[itemsNFe]:
        return asyncio.run(self.cx.listItensParaNFe(filtroNumeroPedido(NUMERO_PEDIDO=numero_pedido)))

    def setTributoItemPedido(self, numero_item: int, id_tributo: int):
        asyncio.run(self.cx.setTributoItemPedido(itemTributo(NUMERO_ITEM=numero_item, ID_TRIBUTO=id_tributo)))

    # -- caixa (mesmas rotas/formatos de views/caixa.py::apiCaixa) -------

    def listCaixa(self) -> List[listaDeCaixa]:
        r = self._req('get', 'listCaixa')
        return [listaDeCaixa(**item) for item in (r.json() or [])]

    def listUsuario(self) -> List[listaDeUsuario]:
        r = self._req('get', 'listUsuario')
        return [listaDeUsuario(**item) for item in (r.json() or [])]

    def gravaAberturaCaixa(self, id_usuario: int, valor: float, data_abertura: str) -> int:
        r = self._req(
            'post', 'gravaAberturaCaixa',
            aberturaCaixa(ID_ABERTURA=0, DATA_ABERTURA=data_abertura, ID_USUARIO=id_usuario, VALOR_ABERTURA=valor).__dict__,
        )
        return int(r.text)

    def getCaixa(self, id_caixa: int) -> listaDeCaixa:
        r = self._req('get', 'getCaixa', filtroCAIXA(ID_CAIXA=id_caixa).__dict__)
        return listaDeCaixa(**json.loads(r.text))

    def verificaCaixaAberto(self, id_caixa: int) -> bool:
        r = self._req('get', 'verificaCaixaAberto', filtroCAIXA(ID_CAIXA=id_caixa).__dict__)
        return r.text == 'true'

    # -- fechamento ------------------------------------------------------

    def _filtroFechamento(self, id_caixa: int, forma: str, numero_impressora: int) -> dict:
        return filtroFormasPagtoCaixa(
            ID_CAIXA=id_caixa,
            FORMA_PAGTO=forma or 'DINHEIRO',
            NUMERO_IMPRESSORA=numero_impressora,
        ).__dict__

    def formasPagtoNoCaixa(self, id_caixa: int, numero_impressora: int) -> List[str]:
        r = self._req('get', 'busca_Formas_de_Pagto_no_Caixa', self._filtroFechamento(id_caixa, 'DINHEIRO', numero_impressora))
        return [item['DESCRICAO_FORMA'] for item in (r.json() or [])]

    def totaisPorFormaPagto(self, id_caixa: int, forma: str, numero_impressora: int) -> totaisPorFormaPagto:
        r = self._req('get', 'get_Totais_Por_Forma_Pagto', self._filtroFechamento(id_caixa, forma, numero_impressora))
        return totaisPorFormaPagto(**r.json())

    def totaisFechamento(self, id_caixa: int, forma: str, numero_impressora: int) -> List[dadosFechamento]:
        r = self._req('get', 'get_Totais_Fechamento', self._filtroFechamento(id_caixa, forma, numero_impressora))
        return [dadosFechamento(**item) for item in (r.json() or [])]

    def listaPagamentosPorForma(self, id_caixa: int, forma: str, numero_impressora: int) -> List[listaDePagamentos]:
        r = self._req('get', 'listaPagamentosPorForma', self._filtroFechamento(id_caixa, forma, numero_impressora))
        return [listaDePagamentos(**item) for item in (r.json() or [])]

    def gravaFechamentoCaixa(self, id_caixa: int, forma: str, valor: float, diferenca: float) -> dadosFechamento:
        dados = fCX(
            ID_ABERTURA=id_caixa,
            FORMA_PAGTO=forma,
            VALOR_FECHAMENTO=valor,
            DATA_FECHAMENTO=datetime.strftime(datetime.now(), '%d/%m/%Y %H:%M'),
            DIFERENCA=diferenca,
            ID_FECHAMENTO_LOCAL=0,
            ID_TERMINAL=0,
        )

        r = self._req('post', 'gravaFechamentoCaixa', dados.__dict__)
        return dadosFechamento(**r.json())

    def gravaNSU(self, id_pagamento: int, codigo: str):
        self._req('post', 'gravaNSU', nsu(ID_PAGAMENTO=id_pagamento, NSU=codigo).__dict__)

    def conferePagamento(self, item: listaDePagamentos):
        self._req('post', 'conferePagamento', item.__dict__)

    # -- sangria / reforço (mesmos payloads do Zion Delivery lite) ----------
    # A sangria só é gravada se houver dinheiro em caixa suficiente -- a
    # validação é do backend.

    def listaSangria(self, id_caixa: int, data_abertura: str) -> List[dict]:
        r = self._req('get', 'listaSangria', {'DATA_SANGRIA': data_abertura[0:10], 'ID_CAIXA': id_caixa})
        return r.json() or []

    def gravaSangria(self, id_caixa: int, descricao: str, valor: float):
        self._req('post', 'gravaSangria', {
            'ID_SANGRIA': 0,
            'DATA_SANGRIA': datetime.strftime(datetime.now(), '%d/%m/%Y %H:%M'),
            'DESCRICAO_SANGRIA': descricao,
            'ID_USUARIO': 0,
            'VALOR_SANGRIA': valor,
            'ID_SANGRIA_LOCAL': 0,
            'ID_TERMINAL': 0,
            'ID_ABERTURA': id_caixa,
        })

    def listaReforco(self, id_caixa: int, data_abertura: str) -> List[dict]:
        r = self._req('get', 'listaReforco', {'DATA_REFORCO': data_abertura[0:10], 'ID_CAIXA': id_caixa})
        return r.json() or []

    def gravaReforco(self, id_caixa: int, descricao: str, valor: float):
        self._req('post', 'gravaReforco', {
            'ID_REFORCO': 0,
            'DATA_REFORCO': datetime.strftime(datetime.now(), '%d/%m/%Y %H:%M'),
            'DESCRICAO_REFORCO': descricao,
            'ID_USUARIO': 0,
            'VALOR_REFORCO': valor,
            'ID_REFORCO_LOCAL': 0,
            'ID_TERMINAL': 0,
            'ID_ABERTURA': id_caixa,
        })
