import json
import os
from typing import List
from fastapi import APIRouter

from models.aberturaCaixa import aberturaCaixa
from models.appGarcom import appGarcom
from models.Cliente_Endereco_Transporte import Cliente_Endereco_Transporte
from models.conclusaoPagamento import conclusaoPagamento
from models.consumoPedido import consumoPedido
from models.dadosNFCe import dadosNFCe
from models.dadosPedido import dadosPedido
from models.dadosZe import dadosZe
from models.emissaoNFCe import emissaoNFCe

from models.fechamentoCaixa import fechamentoCaixa
from models.fechamentoMesa import fechamentoMesa
from models.filtroCAIXA import filtroCAIXA
from models.filtroCliente import filtroCliente
from models.filtroDataHora import filtroDataHora
from models.filtroDescricaoProduto import filtroDescricaoProduto
from models.filtroEndereco import filtroEndereco
from models.filtroFormasPagtoCaixa import filtroFormasPagtoCaixa
from models.filtroIDPagamento import filtroIDPagamento
from models.filtroNFCe import filtroNFCe
from models.filtroNumeroPedido import filtroNumeroPedido
from models.filtroPedido import filtroPedido
from models.filtroMesa import filtroMesa
from models.filtroProduto import filtroProduto
from models.filtroTransporte import filtroTransporte
from models.impressao_Pedido import IMPRESSAO_PEDIDO
from models.itemPedidoCaixa import itemPedido
from models.itensSelecionados import itensSelecionados
from models.itemTributo import itemTributo
from models.listaDeEmpresa import listaDeEmpresa
from models.listaDePagamentos import listaDePagamentos
from models.notaAutorizada import notaAutorizada
from models.novaMesa import novaMesa
from models.numeroItemPedido import numeroItemPedido
from models.pagamentoPedido import pagamentoPedido
from models.pedidoCaixa import pedidoCaixa
from models.pedidoCliente import pedidoCliente
from models.pedidoZe import pedidoZe as orderZe
from models.preConta import preConta
from models.preContaServico import preContaServico
from models.TOTAL_PEDIDO import TOTAL_PEDIDO
from models.viasImpressao import viasImpressao

from models.nsu import nsu

from base.checkDatabase import checkTables

from views.caixa import Caixa
from views.cliente import Cliente
from views.CupomFiscal import cupomFiscal
from views.empresa import empresa
from views.pedido import pedidoMesa
from views.produto import produto
from views.reforco import Reforco
from views.sangria import Sangria, SemDinheiroNoCaixa
from views.Transporte import Transporte

from models.filtroReforco import filtroReforco
from models.filtroSangria import filtroSangria
from models.reforco import reforco
from models.sangria import sangria

from fastapi import HTTPException

from cfg.config import Config

router = APIRouter()

@router.get('/getEmpresasIFood')
async def getEmpresasIFood():
    _status = empresa()

    result = None

    try:
        result = await _status.getEmpresasIFood()
    except Exception as ex:
        raise ex
    finally:
        del _status

    return result

@router.get('/getOrigem')
async def getOrigem():
    return Config.ORIGEM

@router.get('/getTaxaServico')
async def getTaxaServico():
    file_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'cfg',
        'taxaServico.json'
    )

    if not os.path.exists(file_path):
        return {"TAXA_SERVICO": 0}

    with open(file_path, 'r', encoding='utf-8') as fi:
        data = json.loads(fi.read())

    return {"TAXA_SERVICO": data.get('TAXA_SERVICO', 0)}

@router.get('/listaMesas')
async def listaMesas(filtro: filtroMesa):
    _status = pedidoMesa()

    result = None

    try:
        result = await _status.listaMesas(filtro)
    except Exception as ex:
        raise ex
    finally:
        del _status

    return result

@router.post('/finalizaPedido')
async def finalizaPedido(record: pedidoCliente):
    _status = pedidoMesa()

    try:
        await _status.finalizaPedido(record)
    except Exception as ex:
        raise ex
    finally:
        del _status

@router.post('/imprimePedido')
async def imprimePedido(record: pedidoCliente, impressao: IMPRESSAO_PEDIDO):
    _status = pedidoMesa()

    try:
        await _status.imprimePedido(record, impressao)
    except Exception as ex:
        raise ex
    finally:
        del _status

@router.get('/copiaDadosPedido')
async def copiaDadosPedido(filtro: filtroPedido):
    _status = pedidoMesa()
    result = ''

    try:
        result = await _status.copiaDadosPedido(filtro)
    except Exception as ex:
        raise ex
    finally:
        del _status

    return result

@router.get("/listFormaPagto")
async def listFormaPagto():
    _pedido = pedidoMesa()
    result = None

    try:
        result = await _pedido.listaFormaPagto()
    except Exception as ex:
        raise ex
    finally:
        del _pedido

    return result

@router.get('/getPedido')
async def getPedido(filtro: filtroPedido):
    _pedido = pedidoMesa()
    result = None

    try:
        result = await _pedido.getPedido(filtro)
    except Exception as ex:
        raise ex
    
    finally:
        del _pedido

    return result

@router.get('/getPedidosZe')
async def getPedidosZe(filtro: filtroDataHora) -> List[orderZe]:
    _pedido = pedidoMesa()
    result = None

    try:
        result = await _pedido.getPedidosZe(filtro)
    except Exception as ex:
        raise ex

    finally:
        del _pedido

    return result

@router.get('/get_Dados_Cliente_Endereco_Transporte')
async def get_Dados_Cliente_Endereco_Transporte(dados: Cliente_Endereco_Transporte):
    _cliente = Cliente()

    retorno = None

    try:
        retorno = await _cliente.get_Dados_Cliente_Endereco_Transporte(dados)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

    return retorno

@router.get('/get_Lista_de_Produtos')
async def get_Lista_de_Produtos():
    _produto = produto()
    result = None

    try:
        result = await _produto.get_Lista_de_Produtos()
    except Exception as ex:
        raise ex
    
    finally:
        del _produto

    return result

@router.get('/get_Lista_Produtos_Cardapio_Digital')
async def get_Lista_Produtos_Cardapio_Digital():
    _produto = produto()
    result = None

    try:
        result = await _produto.get_lista_produtos_cardapio_digital()
    except Exception as ex:
        raise ex

    finally:
        del _produto

    return result

@router.get('/getPrecoProduto')
async def getPrecoProduto(filtro: filtroProduto):
    _produto = produto()
    result = None

    try:
        result = await _produto.getPrecoProduto(filtro)
    except Exception as ex:
        raise ex

    finally:
        del _produto

    return result

@router.get('/listaPagamentos')
async def listaPagamentos(filtro: filtroNumeroPedido):
    _cliente = pedidoMesa()
    retorno = None

    try:
        retorno = await _cliente.listaPagamentos(filtro)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

    return retorno

@router.get('/getTotalPedido')
async def getTotalPedido(filtro: filtroNumeroPedido) -> TOTAL_PEDIDO:
    _cliente = pedidoMesa()
    retorno = None

    try:
        retorno = await _cliente.getTotalPedido(filtro)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

    return retorno

@router.get('/getTotalItensPedido')
async def getTotalItensPedido(filtro: filtroNumeroPedido):
    _cliente = pedidoMesa()
    retorno = None

    try:
        retorno = await _cliente.getTotalItensPedido(filtro)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

    return retorno

@router.get('/getItensPedido')
async def getItensPedido(filtro: filtroNumeroPedido):
    _cliente = pedidoMesa()
    retorno = None

    try:
        retorno = await _cliente.getItensPedido(filtro)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

    return retorno

@router.get('/consultaConsumoMesa')
async def consultaConsumoMesa(MESA: str):
    _cliente = pedidoMesa()
    retorno = None

    try:
        retorno = await _cliente.consultaConsumoMesa(MESA)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

    return retorno

@router.post('/addItem')
async def addItem(record: itemPedido):
    _cliente = pedidoMesa()

    try:
        await _cliente.addItem(record)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

@router.post('/savePedido')
async def savePedido(record: dadosPedido):
    _cliente = pedidoMesa()

    try:
        await _cliente.savePedido(record)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

@router.post('/postPedidoGarcom')
async def postPedidoGarcom(record: appGarcom):
    _pedido = pedidoMesa()
    numeroPedido = -1

    try:
        numeroPedido = await _pedido.postPedidoGarcom(record.pedido, record.itens)
    except Exception as ex:
        raise ex

    finally:
        del _pedido

    return numeroPedido

@router.post('/deletaItemPedido')
async def deletaItemPedido(item: numeroItemPedido):
    _pedido = pedidoMesa()
    result = None

    try:
        result = await _pedido.deletaItemPedido(item)
    except Exception as ex:
        raise ex
    
    finally:
        del _pedido

    return result

@router.get('/buscaCliente')
async def buscaCliente(filtro: filtroCliente):
    _cliente = Cliente()
    result = None

    try:
        result = await _cliente.buscaCliente(filtro)
    except Exception as ex:
        raise ex
    
    finally:
        del _cliente

    return result

@router.get('/buscaTransporte')
async def buscaTransporte(filtro: filtroTransporte):
    _cliente = Transporte()
    result = None

    try:
        result = await _cliente.buscaTransporte(filtro)
    except Exception as ex:
        raise ex
    
    finally:
        del _cliente

    return result

@router.get('/buscaEndereco')
async def buscaEndereco(filtro: filtroEndereco):
    _cliente = Cliente()
    result = None

    try:
        result = await _cliente.buscaEndereco(filtro)
    except Exception as ex:
        raise ex
    
    finally:
        del _cliente

    return result

@router.post('/deleteItemPagamento')
async def deleteItemPagamento(filtro: filtroIDPagamento):
    _cliente = pedidoMesa()

    try:
        await _cliente.deleteItemPagamento(filtro)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

@router.post('/addItemPagamento')
async def addItemPagamento(dados: pagamentoPedido):
    _cliente = pedidoMesa()

    try:
        await _cliente.addItemPagamento(dados)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

@router.post('/concluiPagamento')
async def concluiPagamento(dados: conclusaoPagamento):
    _cliente = pedidoMesa()

    try:
        await _cliente.concluiPagamento(dados)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

@router.post('/gravaFechamentoMesa')
async def gravaFechamentoMesa(dados: fechamentoMesa):
    _cliente = pedidoMesa()

    try:
        await _cliente.gravaFechamentoMesa(dados)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

@router.post('/emiteNFCe')
async def emiteNFCe(dados: emissaoNFCe):
    _cliente = pedidoMesa()

    try:
        await _cliente.emiteNFCe(dados)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

@router.post('/atualizaCpfNFCe')
async def atualizaCpfNFCe(dados: emissaoNFCe):
    _cliente = pedidoMesa()

    try:
        await _cliente.atualizaCpfNFCe(dados)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

@router.get('/checaEmissaoNFCe')
async def checaEmissaoNFCe(filtro: filtroNumeroPedido):
    _cliente = pedidoMesa()

    result = None

    try:
        result = await _cliente.checaEmissaoNFCe(filtro)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

    return result

@router.get('/getNFCe')
async def getNFCe(filtro: filtroNFCe):
    _cliente = pedidoMesa()

    retorno = []

    try:
        retorno = await _cliente.getNFCe(filtro)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

    return retorno

@router.post('/finalizaNFCe_V2')
async def finalizaNFCe_V2(nota: notaAutorizada):
    _cliente = pedidoMesa()

    try:
        await _cliente.finalizaNFCe_V2(nota)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

@router.post('/impactDatabase')
async def impactDatabase():
    ct = checkTables()
    await ct.impactDatabase()

@router.get('/getFiscalCliente')
async def getFiscalCliente(filtro: filtroNumeroPedido):
    _cliente = Cliente()

    result = None

    try:
        result = await _cliente.getFiscalCliente(filtro)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

    return result

@router.get('/listaEmpresa')
async def listaEmpresa():
    _cliente = pedidoMesa()

    result = None

    try:
        result = await _cliente.listaEmpresa()
    except Exception as ex:
        raise ex

    finally:
        del _cliente

    return result

@router.post('/atualizaMerchantID')
async def atualizaMerchantID(record: listaDeEmpresa):
    _cliente = pedidoMesa()

    try:
        await _cliente.atualizaMerchantID(record)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

@router.get('/getLoginZe')
async def getLoginZe():
    _cliente = pedidoMesa()

    result = None

    try:
        result = await _cliente.getLoginZe()
    except Exception as ex:
        raise ex

    finally:
        del _cliente

    return result

@router.post('/atualizaDadosZe')
async def atualizaDadosZe(dados: dadosZe):
    _cliente = pedidoMesa()

    try:
        await _cliente.atualizaDadosZe(dados)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

@router.get('/busca_Formas_de_Pagto_no_Caixa')
async def busca_Formas_de_Pagto_no_Caixa(filtro: filtroFormasPagtoCaixa):
    _caixa = Caixa()
    retorno = None

    try:
        retorno = await _caixa.busca_Formas_de_Pagto_no_Caixa(
            filtro
            )
    except Exception as ex:
        raise ex
    finally:
        del _caixa

    return retorno 

@router.get('/get_Totais_Por_Forma_Pagto')
async def get_Totais_Por_Forma_Pagto(filtro: filtroFormasPagtoCaixa):
    _caixa = Caixa()
    retorno = None
    try:
        retorno = await _caixa.get_Totais_Por_Forma_Pagto(
            filtro
            )
    except Exception as ex:
        print(ex.args)
    finally:
        del _caixa

    return retorno 

@router.get('/verificaCaixaAberto')
async def verificaCaixaAberto(filtro: filtroCAIXA):
    _caixa = Caixa()
    retorno = None

    try:
        retorno = await _caixa.verificaCaixaAberto(
            filtro
            )
    except Exception as ex:
        raise ex
    finally:
        del _caixa

    return retorno

@router.get('/listaPagamentosPorForma')
async def listaPagamentosPorForma(filtro: filtroFormasPagtoCaixa):
    _caixa = Caixa()
    retorno = []

    try:
        retorno = await _caixa.listaPagamentosPorForma(
            filtro
            )
    except Exception as ex:
        print(ex.args)
    finally:
        del _caixa

    return retorno

@router.post('/gravaNSU')
async def gravaNSU(dados: nsu):
    _caixa = Caixa()

    try:
        await _caixa.gravaNSU(dados)
    except Exception as ex:
        raise ex
    finally:
        del _caixa

@router.post('/gravaFechamentoCaixa')
async def gravaFechamentoCaixa(dados: fechamentoCaixa):
    _caixa = Caixa()
    result = None
    
    try:
        result = await _caixa.gravaFechamentoCaixa(dados)
    except Exception as ex:
        raise ex
    finally:
        del _caixa

    return result

@router.get('/get_Totais_Fechamento')
async def get_Totais_Fechamento(filtro: filtroFormasPagtoCaixa):
    _caixa = Caixa()
    result = None

    try:
        result = await _caixa.get_Totais_Fechamento(filtro)
    except Exception as ex:
        raise ex
    finally:
        del _caixa

    return result

@router.post('/setImpressaoCaixa')
async def setImpressaoCaixa(filtro: filtroFormasPagtoCaixa):
    _caixa = Caixa()
    result = None

    try:
        result = await _caixa.setImpressaoCaixa(filtro)
    except Exception as ex:
        raise ex
    finally:
        del _caixa

    return result

@router.get('/getResumoFechamento')
async def getResumoFechamento(filtro: filtroCAIXA):
    _caixa = Caixa()
    result = None

    try:
        result = await _caixa.getResumoFechamento(filtro)
    except Exception as ex:
        raise ex
    finally:
        del _caixa

    return result

@router.get('/getResumoFechamentoPorOrigem')
async def getResumoFechamentoPorOrigem(filtro: filtroCAIXA):
    _caixa = Caixa()
    result = None

    try:
        result = await _caixa.getResumoFechamentoPorOrigem(filtro)
    except Exception as ex:
        raise ex
    finally:
        del _caixa

    return result

@router.get('/printSangria')
async def printSangria(filtro: filtroCAIXA):
    _caixa = Caixa()
    result = None

    try:
        result = await _caixa.printSangria(filtro)
    except Exception as ex:
        raise ex
    finally:
        del _caixa

    return result

# -- sangria / reforço (mesmas rotas e payloads do Zion Delivery) ----------

@router.get('/listaSangria')
async def listaSangria(filtro: filtroSangria):
    _sangria = Sangria()
    result = None

    try:
        result = await _sangria.listSangria(filtro)
    except Exception as ex:
        raise ex
    finally:
        del _sangria

    return result

@router.post('/gravaSangria')
async def gravaSangria(dados: sangria):
    _sangria = Sangria()
    retorno = None

    try:
        retorno = await _sangria.gravaSangria(dados)
    except SemDinheiroNoCaixa as ex:
        # 400 com a mensagem, pra tela mostrar o motivo de verdade em vez
        # de "Internal Server Error".
        raise HTTPException(status_code=400, detail=str(ex))
    except Exception as ex:
        raise ex
    finally:
        del _sangria

    return retorno

@router.get('/listaReforco')
async def listaReforco(filtro: filtroReforco):
    _reforco = Reforco()
    result = None

    try:
        result = await _reforco.listReforco(filtro)
    except Exception as ex:
        raise ex
    finally:
        del _reforco

    return result

@router.post('/gravaReforco')
async def gravaReforco(dados: reforco):
    _reforco = Reforco()
    retorno = None

    try:
        retorno = await _reforco.gravaReforco(dados)
    except Exception as ex:
        raise ex
    finally:
        del _reforco

    return retorno

@router.get("/listUsuario")
async def listUsuario():
    _caixa = Caixa()
    result = None

    try:
        result = await _caixa.listUsuario()
    except Exception as ex:
        raise ex
    finally:
        del _caixa

    return result

@router.get("/getCaixa")
async def getCaixa(filtro: filtroCAIXA):
    _caixa = Caixa()
    result = None

    try:
        result = await _caixa.getCaixa(filtro)
    except Exception as ex:
        raise ex
    finally:
        del _caixa

    return result

@router.get("/listCaixa")
async def listCaixa():
    _caixa = Caixa()
    result = None

    try:
        result = await _caixa.listCaixa()
    except Exception as ex:
        raise ex
    finally:
        del _caixa

    return result

@router.post('/gravaAberturaCaixa')
async def gravaAberturaCaixa(dados: aberturaCaixa):
    _caixa = Caixa()
    retorno = None
    try:
        retorno = await _caixa.gravaAberturaCaixa(dados)
    except Exception as ex:
        raise ex
    finally:
        del _caixa

    return retorno

@router.get('/listaUltimosCaixas')
async def listaUltimosCaixas():
    _cliente = Caixa()

    retorno = []

    try:
        retorno = await _cliente.listaUltimosCaixas()
    except Exception as ex:
        raise ex

    finally:
        del _cliente

    return retorno

@router.post('/alteraCaixaDoPedido')
async def alteraCaixaDoPedido(dados: pedidoCaixa):
    _cliente = Caixa()

    try:
        await _cliente.alteraCaixaDoPedido(dados)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

@router.post('/atualizaViasImpressao')
async def atualizaViasImpressao(vias: viasImpressao):
    _cliente = Caixa()

    try:
        await _cliente.atualizaViasImpressao(vias)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

@router.get('/getCupomFiscal')
async def getCupomFiscal(filtro: filtroPedido):
    _cliente = cupomFiscal()

    pdf = ''

    try:
        pdf = await _cliente.getPDF(filtro)
    except Exception as ex:
        raise ex

    finally:
        del _cliente

    return pdf

@router.get('/search_items_for_whatsapp')
async def search_items_for_whatsapp(filtro: filtroDescricaoProduto):
    pr = produto()

    retorno = []

    try:
        retorno = await pr.search_items_for_whatsapp(filtro)
    except Exception as ex:
        raise ex

    finally:
        del pr

    return retorno

@router.get('/getMesasLivres')
async def getMesasLivres():
    pr = pedidoMesa()

    retorno = []

    try:
        retorno = await pr.getMesasLivres()
    except Exception as ex:
        raise ex

    finally:
        del pr

    return retorno

@router.post('/abreNovaMesa')
async def abreNovaMesa(record: novaMesa):
    pr = pedidoMesa()

    try:
        pr.abreNovaMesa(record)
    except Exception as ex:
        raise ex

    finally:
        del pr

@router.post('/cancelaAberturaMesa')
async def cancelaAberturaMesa(dados: filtroMesa):
    pr = pedidoMesa()

    try:
        await pr.cancelaAberturaMesa(dados)
    except Exception as ex:
        raise ex

    finally:
        del pr

@router.post('/abreConsumoMesa')
async def abreConsumoMesa(pedido: consumoPedido):
    pr = pedidoMesa()

    retorno = None

    try:
        retorno = await pr.abreConsumoMesa(pedido)
    except Exception as ex:
        raise ex

    finally:
        del pr

    return retorno

@router.post('/imprimePreConta')
async def imprimePreConta(filtro: preConta):
    pr = pedidoMesa()

    try:
        await pr.imprimePreConta(filtro)
    except Exception as ex:
        raise ex

    finally:
        del pr

@router.post('/imprimePreContaServico')
async def imprimePreContaServico(filtro: preContaServico):
    pr = pedidoMesa()

    try:
        await pr.imprimePreContaServico(filtro)
    except Exception as ex:
        raise ex

    finally:
        del pr

@router.post('/enviaPedidoCozinha')
async def enviaPedidoCozinha(itens: itensSelecionados):
    pr = pedidoMesa()

    try:
        await pr.enviaPedidoCozinha(itens)
    except Exception as ex:
        raise ex

    finally:
        del pr

# Variantes para terminais que imprimem localmente (appLite, impressora
# escolhida pelo nome): gravam o mesmo que imprimePreConta /
# enviaPedidoCozinha, mas sem acionar a impressão do serviço Zion PDV.

@router.post('/registraPreConta')
async def registraPreConta(filtro: preConta):
    pr = pedidoMesa()

    try:
        await pr.registraPreConta(filtro)
    except Exception as ex:
        raise ex

    finally:
        del pr

@router.post('/registraEnvioCozinha')
async def registraEnvioCozinha(itens: itensSelecionados):
    pr = pedidoMesa()

    try:
        await pr.registraEnvioCozinha(itens)
    except Exception as ex:
        raise ex

    finally:
        del pr

@router.get('/getItensImpressaoCozinha')
async def getItensImpressaoCozinha(filtro: filtroNumeroPedido):
    pr = pedidoMesa()
    retorno = []

    try:
        retorno = await pr.getItensImpressaoCozinha(filtro)
    except Exception as ex:
        raise ex

    finally:
        del pr

    return retorno

@router.get('/listTributo')
async def listTributo():
    ped = pedidoMesa()

    retorno = []

    try:
        retorno = await ped.listTributo()
    except Exception as ex:
        raise ex

    finally:
        del ped

    return retorno

@router.get('/listItensParaNFe')
async def listItensParaNFe(filtro: filtroNumeroPedido):
    ped = pedidoMesa()

    retorno = []

    try:
        retorno = await ped.listItensParaNFe(filtro)
    except Exception as ex:
        raise ex

    finally:
        del ped

    return retorno

@router.post('/setTributoItemPedido')
async def setTributoItemPedido(item: itemTributo):
    ped = pedidoMesa()

    try:
        await ped.setTributoItemPedido(item)
    except Exception as ex:
        raise ex

    finally:
        del ped

@router.post('/conferePagamento')
async def conferePagamento(record: listaDePagamentos):
    ped = pedidoMesa()

    try:
        await ped.conferePagamento(record)
    except Exception as ex:
        raise ex

    finally:
        del ped
