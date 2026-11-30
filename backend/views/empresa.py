from typing import List

from base.qBase import qBase
from infra.repositories.empresaRepository import EmpresaRepository

from models.listEmpresa import listEmpresa

class empresa:
    def __init__(self):
        self.qBase = qBase()

        self._empresas = EmpresaRepository()

    async def getEmpresasIFood(self) -> List[listEmpresa]:

        query = self._empresas.listar_ifood()

        retorno = [
            listEmpresa(
                ID_EMPRESA=item.ID_EMPRESA,
                NOME_FANTASIA=item.NOME_FANTASIA,
                CNPJ=item.CNPJ,
                STATUS=''
            )
            for item in query
        ]

        return retorno
