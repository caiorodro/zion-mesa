import json
import os

from models.prefServer import prefServer
from models.statusDePedido import statusDePedido

class Config(object):
    DEBUG = False
    TESTING = False
    SECRET_KEY = os.getenv("SECRET_KEY") or __import__("secrets").token_hex(32)

    PORT_MYSQL = 3306
    DB_SERVER_NAME = f"localhost:{PORT_MYSQL}"
    DB_NAME = "zion"
    DB_USERNAME = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")

    ZIP_ADDRESS = 'http://127.0.0.1:1199/csv/'
    URL_PRODUTOS = 'app/templates/assets/images/'

    PDF_FILES = 'PDF'

    SESSION_COOKIE_SECURE = False
    URL_SERVER = '0.0.0.0'
    PORT_SERVER = 2005

    filePref = 'cfg/prefServer.json'
    objPref = None

    try:
        if os.path.exists(filePref):
            with open(filePref, 'r', encoding='utf-8') as fi:
                objPref = prefServer(**json.loads(fi.read()))

            URL_SERVER = objPref.SERVER
            PORT_SERVER = objPref.PORT
            PORT_MYSQL = objPref.PORT_MYSQL
            DB_NAME = objPref.DB_NAME

            DB_SERVER_NAME = f"localhost:{PORT_MYSQL}"
    except Exception as ex:
        print(ex.args)

    ORIGEM_DELIVERY = (
        'Zé delivery',
        'IFood',
        'AnotaAi',
        'Goomer',
        'Delivery próprio'
    )

    ORIGEM = (
        'Todos',
        'Mesa',
        'Balcão'
    )

    STATUS = [
        statusDePedido(
            ID_STATUS=3,
            DESCRICAO='Finalizado'
        ),
        statusDePedido(
            ID_STATUS=5,
            DESCRICAO='Cancelado'
        ),
        statusDePedido(
            ID_STATUS=8,
            DESCRICAO='Em rota'
        ),
        statusDePedido(
            ID_STATUS=9,
            DESCRICAO='Motoboy retornando'
        ),
        statusDePedido(
            ID_STATUS=1,
            DESCRICAO='Enviado'
        )
    ]

    def getStatus(item):
        list1 = list(
            filter(lambda e: e.ID_STATUS == item.STATUS_PEDIDO, Config.STATUS)
        )

        return list1[0].DESCRICAO if len(list1) > 0 else ''


class ProductionConfig(Config):
    pass

class DevelopmentConfig(Config):
    DEBUG = False
    TESTING = False
    SECRET_KEY = os.getenv("SECRET_KEY") or __import__("secrets").token_hex(32)

    DB_SERVER_NAME = "localhost:3306"
    DB_NAME = "zion"
    DB_USERNAME = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")

    ZIP_ADDRESS = 'http://127.0.0.1:2005/csv/'

    SESSION_COOKIE_SECURE = False
    URL_PRODUTOS = 'app/templates/assets/images/'

    URL_RELATORIOS = 'app/templates/PDF/'

class TestingConfig(Config):
    TESTING = True

    DB_SERVER_NAME = "localhost:3306"
    DB_NAME = "zion_thermo"
    DB_USERNAME = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")

    ZIP_ADDRESS = 'http://127.0.0.1:1199/csv'

    SESSION_COOKIE_SECURE = False
