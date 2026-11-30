
from datetime import datetime
import json
import os
import socket
from typing import List

from models.ipPort import ipPort
from models.prefServer import prefServer

class Reconfig:
    def __init__(self):
        pass

    async def getIP_Addresses(self) -> List[str]:
        devices = os.popen("arp -a").read()
        lista = devices.split('\n')

        lista = [item.strip() for item in lista]
        lista = [item for item in lista if item.startswith('192.168')]
        lista = [item[0: item.index(' ')] for item in lista]

        return lista

    async def scanPorts(self, ip: str) -> ipPort:
        ports = [1174, 1199, 2002, 2005]

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)

        for port in ports:
            result = sock.connect_ex((ip, port))
            
            if result == 0:
                sock.close()

                return ipPort(IP_ADDRESS=ip, PORT=port)

            sock.close()

        return ipPort(IP_ADDRESS=ip, PORT=0)

    async def scan(self) -> ipPort:
        ips = await self.getIP_Addresses()

        self.message('Buscando novos IPs...')

        found = [await self.scanPorts(ip) for ip in ips]

        retorno = ipPort(
            IP_ADDRESS='', 
            PORT=0
            )

        rec = [item for item in found if item.PORT > 0]

        if len(rec) > 0:
            retorno = rec[0]

        return retorno

    async def reconfigIP(self):
        validIP = await self.scan()

        if validIP.PORT > 0:
            await self.saveNewIP(validIP.IP_ADDRESS)

    async def getUrlFromContentConfig(self, content: str) -> str:
        lista = [item.strip() for item in content.split('\n')]

        filtered = [item for item in lista if 'key="url"' in item]

        if not any(filtered):
            return ''

        urlItem = [item for item in lista if 'key="url"' in item][0]

        str1 = 'key="url"'
        str2 = 'value="'

        w1 = urlItem[urlItem.rindex(str1) + len(str1):]
        w2 = w1[w1.rindex(str2) + len(str2):]

        url = w2[0: w2.rindex('"')]

        return url

    async def update_prefServer_file(self, directory: str, specificFile: str, ip: str):

        for root, dirs, files in os.walk(directory):
            configFile = [os.path.join(root, file) for file in files if specificFile in file]

            for file in configFile:
                content = ''

                with open(file, 'r', encoding='utf-8') as fi:
                    content = fi.read()

                myObj = prefServer(**json.loads(content))

                myObj.SERVER = ip

                with open(file, 'w', encoding='utf-8') as fi:
                    fi.write(
                        json.dumps(myObj.__dict__)
                    )

                    self.message(f'Arquivo {file} reconfigurado!')

    async def update_ZionPrint_file(self, directory: str, specificFile: str, ip: str):

        for root, dirs, files in os.walk(directory):
            configFile = [os.path.join(root, file) for file in files if specificFile in file]

            for file in configFile:
                content = ''

                with open(file, 'r', encoding='utf-8') as fi:
                    content = fi.read()

                url = await self.getUrlFromContentConfig(content)

                if len(url) == 0:
                    continue

                content = content.replace(
                    url, 
                    f'http://{ip}:1174/'
                )

                with open(file, 'w', encoding='utf-8') as fi:
                    fi.write(content)

                    self.message(f'Arquivo {file} reconfigurado!')

    async def saveNewIP(self, ip: str):
        await self.update_prefServer_file(
             os.path.normpath('c:/Softwares'),
             'prefServer.json',
             ip
        )

        await self.update_ZionPrint_file(
             os.path.normpath('c:/ZionPrint'),
             'ZionPrint.exe.config',
             ip
        )

    def message(self, str1: str):
        print(
            f'{datetime.strftime(datetime.today(), "%d/%m/%Y %H:%M")}: {str1}'
        )
