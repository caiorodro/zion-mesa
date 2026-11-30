from datetime import datetime, time
from typing import List
import psutil
import os
import subprocess

import flet as ft

from models.comboProduto import comboProduto

class utils:

    @staticmethod
    def OnlyNumbers(value: str) -> str:
        nums = []

        for i in range(10):
            nums.append(str(i))

        return ''.join(
            [item for item in value if item in nums]
        )
    
    @staticmethod
    def onlyNumbers(value: str) -> str:
        nums = []

        for i in range(10):
            nums.append(str(i))

        nums.append('.')

        return ''.join(
            [item for item in value if item in nums]
        )
    
    @staticmethod
    def onlyNumbers0(value: str) -> str:
        # Igual a OnlyNumbers, mas em minúsculo — nome usado pelo Zeus/
        # nfceZeus.py (portado do PDV) pra limpar CPF/CNPJ/CEP/telefone/
        # NCM/CFOP antes de montar o XML da NF.
        nums = [str(i) for i in range(10)]

        return ''.join(
            [item for item in value if item in nums]
        )

    @staticmethod
    def onlyDigits(value: str) -> str:
        nums = []

        for i in range(10):
            nums.append(str(i))

        nums.append('.')
        nums.append('-')

        return ''.join(
            [item for item in value if item in nums]
        )
    
    @staticmethod
    def toNumber(value: str) -> float:

        if isinstance(value, int):
            value = str(value)

        number = value.replace('.', '')
        number = number.replace(',', '.')

        number = utils.onlyDigits(number)

        return float(number)

    @staticmethod
    def currencyFormat(value: float):
        formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

        if value < 0:
            return f"R$ ({formatted[1:]})"
        
        return f"R$ {formatted}"
    
    @staticmethod
    def validChar(value: str) -> bool:
        notValid = [
            'tab',
            'caps lock',
            'space',
            'del',
            'backspace',
            'shift',
            'control',
            'alt',
            'f1',
            'f2',
            'f3',
            'f4',
            'f5',
            'f6',
            'f7',
            'f8',
            'f9',
            'f10',
            'f12',
            'escape',
            'enter',
            'num lock',
            'numpad decimal',
            'numpad subtract',
            'numpad divide',
            'numpad add',
            'arrow right',
            'arrow left',
            'arrow down',
            'arrow up'
        ]

        return value.lower() not in notValid

    @staticmethod
    def toFloat(value: any) -> float:
        if isinstance(value, str):
            value = float(value.replace(',', '.'))

        return float(value)
    
    @staticmethod
    def displaySaldo(value: float):
        if int(value) == value:
            return int(value)
        
        elif int(value) != value:
            return value

    @staticmethod
    async def isRunning(pName: str) -> bool:

        try:
            retorno = [process for process in psutil.process_iter(['name'])
                        if process.info['name'] == pName]

            return len(retorno) > 0

        except Exception as ex:

            d = utils.OnlyNumbers(
                datetime.strftime(
                    datetime.now(),
                    '%d/%m/%Y %H:%M:%S'
                )
            )

            _file = os.path.join(
                f'{os.getcwd()}/log',
                f'log_{d}.txt'
            )

            with open(_file, 'w') as fi:
                if isinstance(ex.args, tuple):
                    fi.write(str(ex.args[0]))

                elif isinstance(ex.args, str):
                    fi.write(ex.args)

            return False

    @staticmethod
    async def startProcess(pName: str) -> bool:
        if not os.path.exists(pName):
            raise Exception(f'O programa [{pName}] não foi encontrado')
        
        if await utils.isRunning(pName):
            raise Exception(f'O programa [{pName}] já está em execução')
        
        try:
            subprocess.Popen(pName, shell=True)

            return True
        except Exception as ex:

            d = utils.OnlyNumbers(
                datetime.strftime(
                    datetime.now(),
                    '%d/%m/%Y %H:%M:%S'
                )
            )

            _file = os.path.join(
                f'{os.getcwd()}/log',
                f'log_{d}.txt'
            )

            with open(_file, 'w') as fi:
                try:
                    fi.write(ex.args[0])
                except:
                    fi.write(ex.msg)

            return False

    @staticmethod
    async def stopProcess(pName: str) -> bool:

        if not await utils.isRunning(pName):
            return True

        try:
            while await utils.isRunning(pName):
                os.system(f'taskkill /IM {pName} /F')
                time.sleep(1)

            return True
        except Exception as ex:

            d = utils.OnlyNumbers(
                datetime.strftime(
                    datetime.now(),
                    '%d/%m/%Y %H:%M:%S'
                )
            )

            _file = os.path.join(
                f'{os.getcwd()}/log',
                f'log_{d}.txt'
            )

            with open(_file, 'w') as fi:
                try:
                    fi.write(ex.args[0])
                except:
                    fi.write(ex.msg)

            return False

    @staticmethod
    async def restartProcess(pName: str) -> bool:

        if utils.isRunning(pName):
            await utils.stopProcess(pName)

        retorno = await utils.startProcess(pName)

        return retorno

    @staticmethod
    def getSearchList(filtro: str) -> List[str]:
        try:
            lista = filtro.split(' ')

            lista = [item.strip() for item in lista]
            lista = [item for item in lista if len(item) > 0]

            return lista
        except:
            return [filtro]

    @staticmethod
    def applyManyFilters_itemProduct(filtro: str, produtos: List[comboProduto]) -> List[ft.dropdown.Option]:
        listaFiltro = utils.getSearchList(filtro)

        retorno = [
            item
            for item in produtos 
            if item.CODIGO_PRODUTO == filtro or item.CODIGO_EAN == filtro
        ]

        if len(retorno) > 0:
            return retorno

        for item in produtos:
            itemOk = True
            
            for item1 in listaFiltro:                
                if item1 in item.DESCRICAO_PRODUTO:
                    continue

                itemOk = False

            if itemOk:
                retorno.append(item)

        return retorno

    @staticmethod
    def getPrinters() -> List[str]:
        try:
            import win32print

            printers = win32print.EnumPrinters(
                win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
            )

            return [item[2] for item in printers]
        except:
            return []

    @staticmethod
    def getDefaultPrinter() -> str:
        try:
            import win32print

            return win32print.GetDefaultPrinter()
        except:
            return ''

    @staticmethod
    def toDateTimeFormatZion(dateStr: str) -> str:
        dt = None

        try:
            dt = datetime.strptime(dateStr, "%Y-%m-%d %H:%M:%S")
        except:
            pass

        if dt is None:
            try:
                dt = datetime.fromisoformat(dateStr)
            except:
                pass

        if dt is None:
            try:
                dt = datetime.strptime(dateStr, "%d/%m/%Y %H:%M")
            except:
                pass

        if dt is None:
            return ''

        formatted = dt.strftime("%d/%m/%Y %H:%M")

        return formatted