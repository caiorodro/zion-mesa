from typing import List
from datetime import datetime
import os

from base.server import zionAPI

from models.listEmpresa import listEmpresa

class eventos:
    def __init__(self, telaDelivery: any):
        self.api = zionAPI()
        self.dl = telaDelivery

        self.token = None

    async def getEmpresasIFood(self) -> List[listEmpresa]:
        result = self.api.makeRequest(
            'get',
            f'{self.api.url}getEmpresasIFood',
            None
        )

        if result is None:
            self.dl.showAlert(
                f'Erro interno. Verifique se o servidor {self.api.url} está funcionando'
                )

        listResult = []

        if result.status_code == 200:
            message = result.json()

            listResult = [listEmpresa(**item) for item in message]

        elif result.status_code not in [200]: 
            self.dl.showAlert(
                f'Erro interno. Entre em contato com o suporte da Zion\n{result.text}'
                )

        return listResult

    async def generateLog(self, text: str):
        try:
            cwd = os.getcwd()

            dt = datetime.strftime(datetime.now(), '%d_%m_%Y_%H_%M')

            log = os.path.join(
                os.path.normpath(cwd, f'IFood/log/erroLog_{dt}.txt')
            )

            with open(log, 'w', encoding='utf-8') as fi:
                fi.write(text)

            print(text)
        except:
            pass

    def __del__(self):
        pass
