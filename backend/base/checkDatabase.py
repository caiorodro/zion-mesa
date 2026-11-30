from infra import db


class checkTables:
    def __init__(self):
        pass

    async def impactDatabase(self):
        # tb_numero_nota: contador de NF dedicado ao fluxo de emissão via
        # Zeus (Zeus/nfceZeus.py, chamado por pedidoMesa.getNFCe()) —
        # separado de tb_empresa.NUMERO_NFCE, que é outro contador (fluxo
        # antigo, ainda usado por pedidoMesa.emiteNFCe()/concluiPagamento()
        # quando FISCAL=True chega do jeito legado).
        sql = '''create table if not exists tb_numero_nota (
            ID_NUMERO bigint not null AUTO_INCREMENT,
            NUMERO_NF bigint,
            SERIE_NF varchar(10),
            PRIMARY KEY (ID_NUMERO)
        );'''

        db.execute(sql)
