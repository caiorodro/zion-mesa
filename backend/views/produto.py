from decimal import Decimal
import base64
import json
from typing import List

from base.qBase import qBase
from infra.repositories.cardapioDigitalRepository import CardapioDigitalRepository
from infra.repositories.estoqueRepository import EstoqueRepository
from infra.repositories.gradePrecoRepository import GradePrecoRepository
from infra.repositories.produtoRepository import ProdutoRepository

from models.comboProduto import comboProduto
from models.filtroCodigoProduto import filtroCodigoProduto
from models.filtroDescricaoProduto import filtroDescricaoProduto
from models.filtroProduto import filtroProduto
from models.getProduto import getProduto
from models.itemPedidoCaixa import itemPedidoCaixa
from models.itemWhatsApp import itemWhatsApp
from models.listaDeProduto import listaDeProduto
from models.listaProduto import listaProduto
from models.precoAtacado import precoAtacado

class produto:

    def __init__(self, keep=None, idUser=None):
        self.qBase = qBase(keep)

        self._produtos = ProdutoRepository()
        self._grades = GradePrecoRepository()
        self._estoque = EstoqueRepository()
        self._cardapioDigital = CardapioDigitalRepository()

    async def list(self, NOME):

        select1 = self._produtos.listar_ativos(NOME, limite=30)

        lista = [
            listaDeProduto(
                ID_PRODUTO = row.ID_PRODUTO,
                DESCRICAO_PRODUTO = row.DESCRICAO_PRODUTO,
                PRECO_BALCAO = float(row.PRECO_BALCAO) if isinstance(row.PRECO_BALCAO, Decimal) else 0,
                ID_TRIBUTO = row.ID_TRIBUTO
            ).model_dump_json() for row in select1]

        return self.qBase.toRoute(
            json.dumps(lista),
            200)

    async def get_Produto(self, filtro: getProduto):
        row = self._produtos.buscar_resumo_por_id(filtro.ID_PRODUTO)

        select1 = [row] if row is not None else []

        lista = [
            listaDeProduto(
                ID_PRODUTO = row.ID_PRODUTO,
                DESCRICAO_PRODUTO = row.DESCRICAO_PRODUTO,
                PRECO_BALCAO = await self.getPrecoAtacado(
                    getProduto(ID_PRODUTO = row.ID_PRODUTO, QTDE = filtro.QTDE)
                    ),
                ID_TRIBUTO = row.ID_TRIBUTO
            ).model_dump_json() for row in select1]

        return self.qBase.toRoute(
            lista,
            200)

    async def getPrecoAtacado(self, filtro: getProduto):
        preco = self._produtos.preco_balcao_por_id(filtro.ID_PRODUTO)

        if preco is None:
            return self.qBase.toRoute('Produto não econtrado', 500)

        precoBalcao = float(preco.PRECO_BALCAO)

        query = self._grades.buscar_preco_vigente(filtro.ID_PRODUTO, filtro.QTDE)

        retorno = precoBalcao

        for item in query:
            if isinstance(item.PRECO_VENDA, Decimal):
                retorno = float(item.PRECO_VENDA)

        return retorno

    async def routePrecoAtacado(self, filtro: getProduto):

        precoBalcao = await self.getPrecoAtacado(filtro)

        return self.qBase.toRoute(
            precoAtacado(PRECO = precoBalcao).model_dump_json(),
            200)

    async def getPrecoProduto(self, filtro: filtroProduto):
        cardapio = self._cardapioDigital.preco_por_produto(filtro.ID_PRODUTO)

        if cardapio is not None:
            preco = cardapio.PRECO

        elif cardapio is None:
            row = self._produtos.preco_balcao_por_id(filtro.ID_PRODUTO)

            if row is None:
                return self.qBase.toRoute('Produto não encontrado', 404)

            preco = row.PRECO_BALCAO

        if isinstance(preco, Decimal):
            preco = float(preco)

        payload = json.dumps({
            'ID_PRODUTO': filtro.ID_PRODUTO,
            'PRECO_BALCAO': preco
        })

        return self.qBase.toRoute(payload, 200)

    async def buscaProdutoPorCodigo(self, filtro: filtroCodigoProduto):
        lista = []

        filtro.CODIGO = filtro.CODIGO.strip()

        rec = self._produtos.buscar_ativo_por_codigo_pdv(filtro.CODIGO)

        if rec is None:
            rec = self._produtos.buscar_ativo_por_codigo(filtro.CODIGO)

        if rec is not None:
            lista = [
                itemPedidoCaixa(
                    NUMERO_PEDIDO = 0,
                    NUMERO_ITEM = 0,
                    ID_PRODUTO = rec.ID_PRODUTO,
                    DESCRICAO_PRODUTO = rec.DESCRICAO_PRODUTO,
                    QTDE = 1,
                    PRECO = rec.PRECO_BALCAO,
                    TOTAL = rec.PRECO_BALCAO,
                    ID_TRIBUTO = rec.ID_TRIBUTO
            ).model_dump_json()]

        retorno = self.qBase.toRoute(
            lista,
            200)

        return retorno

    async def buscaProdutosSimilares(self, filtro: filtroDescricaoProduto):
        select1 = self._produtos.listar_ativos(filtro.DESCRICAO, limite=50)

        lista = [
            listaProduto(
                ID_PRODUTO = row.ID_PRODUTO,
                DESCRICAO_PRODUTO = row.DESCRICAO_PRODUTO,
                PRECO_BALCAO = float(row.PRECO_BALCAO) if isinstance(row.PRECO_BALCAO, Decimal) else 0,
                ID_TRIBUTO = row.ID_TRIBUTO,
                SALDO = await self.buscaSaldoProduto(
                    filtroProduto(
                        ID_PRODUTO=row.ID_PRODUTO
                        )
                )
            ).model_dump_json() for row in select1]

        retorno = self.qBase.toRoute(
            json.dumps(lista),
            200)

        return retorno

    async def buscaSaldoProduto(self, filtro: filtroProduto) -> float:
        entradas = self._estoque.somar_qtde(filtro.ID_PRODUTO, 0)
        saidas = self._estoque.somar_qtde(filtro.ID_PRODUTO, 1)

        saldo = entradas - saidas

        return saldo

    async def get_Lista_de_Produtos(self) -> List[comboProduto]:
        select1 = self._produtos.listar_para_combo()

        lista = [
            comboProduto(
                ID_PRODUTO = row.ID_PRODUTO,
                CODIGO_PRODUTO = row.CODIGO_PRODUTO,
                CODIGO_EAN = row.CODIGO_PRODUTO_PDV,
                DESCRICAO_PRODUTO = f'{row.DESCRICAO_PRODUTO.upper()}, [{row.CODIGO_PRODUTO}]'
            ) for row in select1
        ]

        return lista

    async def get_lista_produtos_cardapio_digital(self):
        query = self._cardapioDigital.listar_com_opcionais()

        def parse_foto_base64(foto):
            if foto is None:
                return ''

            if isinstance(foto, memoryview):
                foto = foto.tobytes()

            if isinstance(foto, str):
                return foto

            return base64.b64encode(foto).decode('utf-8')

        produtos = {}

        for row in query:
            if row['ID_PRODUTO'] not in produtos:
                produtos[row['ID_PRODUTO']] = {
                    'ID_PRODUTO': row['ID_PRODUTO'],
                    'DESCRICAO_PRODUTO': row['DESCRICAO_PRODUTO'],
                    'DESCRICAO_CARDAPIO': row['DESCRICAO_CARDAPIO'],
                    'ID_TRIBUTO': row['ID_TRIBUTO'],
                    'PRECO': float(row['PRECO']) if isinstance(row['PRECO'], Decimal) else row['PRECO'],
                    'FOTO': parse_foto_base64(row['FOTO_PRODUTO']),
                    'OPCIONAIS': []
                }

            if row['ID_OPCIONAL'] is not None:
                produtos[row['ID_PRODUTO']]['OPCIONAIS'].append({
                    'ID_OPCIONAL': row['ID_OPCIONAL'],
                    'ID_PRODUTO': row['ID_PRODUTO'],
                    'DESCRICAO_OPCIONAL': row['DESCRICAO_OPCIONAL'],
                    'VALOR_OPCIONAL': float(row['VALOR_OPCIONAL']) if isinstance(row['VALOR_OPCIONAL'], Decimal) else row['VALOR_OPCIONAL'],
                    'FOTO_PRODUTO': parse_foto_base64(row['FOTO_OPCIONAL']),
                    'ARQUIVO_FOTO': row['ARQUIVO_FOTO']
                })

        lista = list(produtos.values())

        return self.qBase.toRoute(json.dumps(lista), 200)

    async def search_items_for_whatsapp(self, filtro: filtroDescricaoProduto) -> List[itemWhatsApp]:

        items = []
        br = '\n'
        comma = ','

        if br in filtro.DESCRICAO:
            items = filtro.DESCRICAO.split(br)

        elif comma in filtro.DESCRICAO:
            items = filtro.DESCRICAO.split(comma)

        elif br in filtro.DESCRICAO and comma in filtro.DESCRICAO:
            items = filtro.DESCRICAO.split(br)

        items = [item.strip() for item in items if len(item.strip()) > 0]
        retorno = []

        for item in items:
            retorno.extend(await self.get_items_for_whatsapp(item))

        return retorno

    async def get_items_for_whatsapp(self, filtro: str) -> List[itemWhatsApp]:
        select1 = self._produtos.listar_ativos(filtro, limite=None)

        retorno = [
            itemWhatsApp(
                ID_PRODUTO=item.ID_PRODUTO,
                DESCRICAO_PRODUTO=item.DESCRICAO_PRODUTO,
                PRECO_BALCAO=float(item.PRECO_BALCAO)
            )
            for item in select1
        ]

        return retorno
