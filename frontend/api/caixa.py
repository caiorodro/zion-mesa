import json
from typing import List

from base.server import zionAPI

from models.aberturaCaixa import aberturaCaixa
from models.itemPedido import itemPedidoCaixa
from models.filtroCAIXA import filtroCAIXA
from models.filtroCodigoProduto import filtroCodigoProduto
from models.filtroDescricaoProduto import filtroDescricaoProduto
from models.filtroListaProduto import filtroListaProduto
from models.filtroNumeroPedido import filtroNumeroPedido

from models.itemsNFe import itemsNFe
from models.itemTributo import itemTributo
from models.listaDeCaixa import listaDeCaixa
from models.listaDeUsuario import listaDeUsuario
from models.listaFormaPagto import listaFormaPagto
from models.listaProduto import listaProduto
from models.listaDeTributo import listaDeTributo

class caixa:
    def __init__(self):
        self.util = zionAPI()
        self.url = self.util.url

    def listaAtendimento(self, NUMERO_PEDIDO: int) -> List[itemPedidoCaixa]:
       
        result = self.util.makeRequest(
            'get',
            f'{self.url}listaAtendimento',
            { "NUMERO_PEDIDO": NUMERO_PEDIDO }
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        listResult = []

        if result.status_code == 200:

            list1 = result.json()[0]['message']

            list2 = [json.loads(item) for item in list1]

            listResult = [itemPedidoCaixa(**item) for item in list2]

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return listResult

    def buscaProdutoPorCodigo(self, filtro: filtroCodigoProduto) -> List[itemPedidoCaixa]:
        result = self.util.makeRequest(
            'get',
            f'{self.url}buscaProdutoPorCodigo',
            filtro.__dict__
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        listResult = []

        if result.status_code == 200:

            list1 = result.json()[0]['message']

            list2 = [json.loads(item) for item in list1]

            listResult = [itemPedidoCaixa(**item) for item in list2]

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return listResult

    def buscaProdutosSimilares(self, filtro: filtroDescricaoProduto) -> List[listaProduto]:
        result = self.util.makeRequest(
            'get',
            f'{self.url}buscaProdutosSimilares',
            filtro.__dict__
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        listResult = []

        if result.status_code == 200:

            list1 = result.json()[0]['message']

            list2 = json.loads(list1)

            listResult = [listaProduto(**json.loads(item)) for item in list2]

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return listResult

    def listFormaPagto(self, filtro: filtroListaProduto) -> List[listaFormaPagto]:
        result = self.util.makeRequest(
            'get',
            f'{self.url}listFormaPagto',
            filtro.__dict__
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        listResult = []

        if result.status_code == 200:

            list1 = result.json()[0]['message']

            listResult = [listaFormaPagto(**json.loads(item)) for item in list1]

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return listResult

    def listCaixa(self):
        result = self.util.makeRequest(
            'get',
            f'{self.url}listCaixa',
            None
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        listResult = []

        if result.status_code == 200:

            list1 = result.json()[0]['message']

            listResult = [listaDeCaixa(**json.loads(item)) for item in list1]

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return listResult
    
    def gravaAberturaCaixa(self, dados: aberturaCaixa) -> int:
        result = self.util.makeRequest(
            'post',
            f'{self.url}gravaAberturaCaixa',
            dados.__dict__
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        retorno = -1

        if result.status_code == 200:
            retorno = int(result.text)

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return retorno
    
    async def getCaixa(self, ID_CAIXA: int) -> listaDeCaixa:
        result = self.util.makeRequest(
            'get',
            f'{self.url}getCaixa',
            filtroCAIXA(
                ID_CAIXA = ID_CAIXA
            ).__dict__
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        retorno = -1

        if result.status_code == 200:
            rec = result.text

            retorno = listaDeCaixa(**json.loads(rec))

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return retorno
    
    def listUsuario(self):
        result = self.util.makeRequest(
            'get',
            f'{self.url}listUsuario',
            None
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        listResult = []

        if result.status_code == 200:

            list1 = result.json()[0]['message']

            listResult = [listaDeUsuario(**json.loads(item)) for item in list1]

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return listResult
    
    def saveOrder(self, order: dict) -> bool:
        result = self.util.makeRequest(
            'post',
            f'{self.url}saveOrder',
            order
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        if result.status_code == 200:
           return True 

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

    def verificaCaixaAberto(self, filtro: filtroCAIXA) -> bool:
        result = self.util.makeRequest(
            'get',
            f'{self.url}verificaCaixaAberto',
            filtro.__dict__
        )

        if result is None:
            raise Exception(f'Erro interno. Verifique se o servidor {self.url} está funcionando')

        retorno = False

        if result.status_code == 200:
            rec = result.text

            retorno = rec == 'true'

        elif result.status_code not in [200]:
            raise Exception(f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}')

        return retorno

    async def listTributo(self) -> List[listaDeTributo]:
        result = self.util.makeRequest("get", f"{self.url}listTributo", None)

        if result is None:
            raise Exception(
                f"Erro interno. Verifique se o servidor {self.url} está funcionando"
            )

        listResult = []

        if result.status_code == 200:
            list1 = result.json()

            listResult = [listaDeTributo(**item) for item in list1]

        elif result.status_code not in [200]:
            raise Exception(
                f"Erro interno. Entre em contato com o suporte da Zion\n{result.text}"
            )

        return listResult

    async def listItensParaNFe(self, filtro: filtroNumeroPedido) -> List[itemsNFe]:
        result = self.util.makeRequest(
            "get", 
            f"{self.url}listItensParaNFe", 
            filtro.__dict__
        )

        if result is None:
            raise Exception(
                f"Erro interno. Verifique se o servidor {self.url} está funcionando"
            )

        listResult = []

        if result.status_code == 200:
            list1 = result.json()

            listResult = [itemsNFe(**item) for item in list1]

        elif result.status_code not in [200]:
            raise Exception(
                f"Erro interno. Entre em contato com o suporte da Zion\n{result.text}"
            )

        return listResult
    
    async def setTributoItemPedido(self, item: itemTributo):
        result = self.util.makeRequest(
            "post", 
            f"{self.url}setTributoItemPedido", 
            item.__dict__
        )

        if result is None:
            raise Exception(
                f"Erro interno. Verifique se o servidor {self.url} está funcionando"
            )

        if result.status_code == 200:
            pass

        elif result.status_code not in [200]:
            raise Exception(
                f"Erro interno. Entre em contato com o suporte da Zion\n{result.text}"
            )
