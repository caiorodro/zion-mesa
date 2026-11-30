"""Acesso a dados da tabela tb_cliente."""

from types import SimpleNamespace
from typing import List, Optional

from infra import db

_COLUNAS_COMPLETAS = (
    "ID_CLIENTE, NOME_CLIENTE, CPF, ENDERECO_CLIENTE, NUMERO_ENDERECO, COMPLEMENTO_ENDERECO, "
    "BAIRRO_CLIENTE, CEP_CLIENTE, MUNICIPIO_CLIENTE, UF_CLIENTE, TELEFONE_CLIENTE, EMAIL_CLIENTE, "
    "ID_EMPRESA, IE, BLACK_LIST, NOME_FANTASIA_CLIENTE, OBS_CLIENTE, TAXA_ENTREGA"
)


class ClienteRepository:
    def buscar_por_nome_exato(self, nome: str, conn=None) -> Optional[SimpleNamespace]:
        """Linha completa — usado por pedidoMesa._get_consumidor_final()."""
        sql = f"SELECT {_COLUNAS_COMPLETAS} FROM tb_cliente WHERE NOME_CLIENTE = %s"
        params = (nome,)

        if conn is not None:
            return db.query_one_in(conn, sql, params, map_cls=SimpleNamespace)
        return db.query_one(sql, params, map_cls=SimpleNamespace)

    def buscar_id_por_nome_like(self, nome: str, conn=None) -> Optional[SimpleNamespace]:
        """Usado por pedidoMesa.checaConsumidorFinal()."""
        sql = "SELECT ID_CLIENTE FROM tb_cliente WHERE NOME_CLIENTE LIKE %s"
        params = (f"%{nome}%",)

        if conn is not None:
            return db.query_one_in(conn, sql, params, map_cls=SimpleNamespace)
        return db.query_one(sql, params, map_cls=SimpleNamespace)

    def inserir_consumidor_final(
        self, nome, endereco, numero_endereco, complemento, bairro, cep, municipio, uf,
        telefone, email, id_empresa, conn=None
    ) -> int:
        """INSERT específico de pedidoMesa.checaConsumidorFinal() — usa colunas
        (SENHA_CLIENTE, NICKNAME, METADE, UM_TERCO) que existem em tb_cliente no
        banco real mas não estavam declaradas na Table('tb_cliente', ...) do
        SQLAlchemy nem em base/mapTable.py.mapCliente (confirmado via DESCRIBE);
        o INSERT original teria falhado em tempo de execução se algum dia esse
        branch fosse de fato alcançado (na prática o cliente CONSUMIDOR FINAL
        já existe, então nunca era exercitado)."""
        sql = (
            "INSERT INTO tb_cliente "
            "(ID_CLIENTE, NOME_CLIENTE, ENDERECO_CLIENTE, NUMERO_ENDERECO, COMPLEMENTO_ENDERECO, "
            "BAIRRO_CLIENTE, CEP_CLIENTE, MUNICIPIO_CLIENTE, UF_CLIENTE, TELEFONE_CLIENTE, "
            "EMAIL_CLIENTE, ID_EMPRESA, SENHA_CLIENTE, NICKNAME, METADE, UM_TERCO, CPF, IE, "
            "TAXA_ENTREGA) VALUES (0, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, '', '', 1, 1, "
            "'ISENTO', 'ISENTO', 0)"
        )
        params = (
            nome, endereco, numero_endereco, complemento, bairro, cep, municipio, uf,
            telefone, email, id_empresa
        )

        if conn is not None:
            return db.execute_in(conn, sql, params)
        return db.execute(sql, params)

    def buscar_por_cpf(self, cpf: str) -> List[SimpleNamespace]:
        sql = "SELECT ID_CLIENTE, NOME_CLIENTE, CPF, TELEFONE_CLIENTE FROM tb_cliente WHERE CPF = %s"
        return db.query_all(sql, (cpf,), map_cls=SimpleNamespace)

    def buscar_por_telefone(self, telefone: str) -> List[SimpleNamespace]:
        sql = "SELECT ID_CLIENTE, NOME_CLIENTE, CPF, TELEFONE_CLIENTE FROM tb_cliente WHERE TELEFONE_CLIENTE = %s"
        return db.query_all(sql, (telefone,), map_cls=SimpleNamespace)

    def buscar_por_nome(self, nome: str, limite: int = 150) -> List[SimpleNamespace]:
        sql = (
            "SELECT ID_CLIENTE, NOME_CLIENTE, CPF, TELEFONE_CLIENTE FROM tb_cliente "
            "WHERE NOME_CLIENTE LIKE %s LIMIT %s"
        )
        return db.query_all(sql, (f"%{nome}%", limite), map_cls=SimpleNamespace)

    def buscar_nome_telefone(self, id_cliente: int) -> Optional[SimpleNamespace]:
        sql = "SELECT ID_CLIENTE, NOME_CLIENTE, TELEFONE_CLIENTE FROM tb_cliente WHERE ID_CLIENTE = %s"
        return db.query_one(sql, (id_cliente,), map_cls=SimpleNamespace)

    def buscar_para_lista(self, filtro: str, limite: int = 200) -> List[SimpleNamespace]:
        """ID_CLIENTE/NOME_CLIENTE/NOME_FANTASIA_CLIENTE/TELEFONE_CLIENTE — usado
        por Cliente.listaCliente(). Sem `filtro`, traz todos (até `limite`); com
        `filtro`, casa por nome, nome fantasia ou telefone."""
        sql = "SELECT ID_CLIENTE, NOME_CLIENTE, NOME_FANTASIA_CLIENTE, TELEFONE_CLIENTE FROM tb_cliente"
        params: list = []

        if filtro:
            sql += (
                " WHERE NOME_CLIENTE LIKE %s OR NOME_FANTASIA_CLIENTE LIKE %s OR TELEFONE_CLIENTE LIKE %s"
            )
            coringa = f"%{filtro}%"
            params.extend([coringa, coringa, coringa])

        sql += " LIMIT %s"
        params.append(limite)

        return db.query_all(sql, tuple(params), map_cls=SimpleNamespace)

    def buscar_completo_por_id(self, id_cliente: int) -> Optional[SimpleNamespace]:
        sql = f"SELECT {_COLUNAS_COMPLETAS} FROM tb_cliente WHERE ID_CLIENTE = %s"
        return db.query_one(sql, (id_cliente,), map_cls=SimpleNamespace)

    def inserir(self, cliente) -> int:
        sql = (
            "INSERT INTO tb_cliente "
            "(ID_CLIENTE, NOME_CLIENTE, CPF, ENDERECO_CLIENTE, NUMERO_ENDERECO, COMPLEMENTO_ENDERECO, "
            "BAIRRO_CLIENTE, CEP_CLIENTE, MUNICIPIO_CLIENTE, UF_CLIENTE, TELEFONE_CLIENTE, EMAIL_CLIENTE, "
            "ID_EMPRESA, IE, BLACK_LIST, NOME_FANTASIA_CLIENTE, OBS_CLIENTE, TAXA_ENTREGA) "
            "VALUES (0, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"
        )
        return db.execute(sql, (
            cliente.NOME_CLIENTE, cliente.CPF, cliente.ENDERECO_CLIENTE, cliente.NUMERO_ENDERECO,
            cliente.COMPLEMENTO_ENDERECO, cliente.BAIRRO_CLIENTE, cliente.CEP_CLIENTE,
            cliente.MUNICIPIO_CLIENTE, cliente.UF_CLIENTE, cliente.TELEFONE_CLIENTE,
            cliente.EMAIL_CLIENTE, cliente.ID_EMPRESA, cliente.IE, cliente.BLACK_LIST,
            cliente.NOME_FANTASIA_CLIENTE, cliente.OBS_CLIENTE, cliente.TAXA_ENTREGA
        ))

    def atualizar(self, id_cliente: int, cliente) -> None:
        sql = (
            "UPDATE tb_cliente SET NOME_CLIENTE = %s, CPF = %s, ENDERECO_CLIENTE = %s, "
            "NUMERO_ENDERECO = %s, COMPLEMENTO_ENDERECO = %s, BAIRRO_CLIENTE = %s, CEP_CLIENTE = %s, "
            "MUNICIPIO_CLIENTE = %s, UF_CLIENTE = %s, TELEFONE_CLIENTE = %s, EMAIL_CLIENTE = %s, "
            "ID_EMPRESA = %s, IE = %s, BLACK_LIST = %s, NOME_FANTASIA_CLIENTE = %s, OBS_CLIENTE = %s, "
            "TAXA_ENTREGA = %s WHERE ID_CLIENTE = %s"
        )
        db.execute(sql, (
            cliente.NOME_CLIENTE, cliente.CPF, cliente.ENDERECO_CLIENTE, cliente.NUMERO_ENDERECO,
            cliente.COMPLEMENTO_ENDERECO, cliente.BAIRRO_CLIENTE, cliente.CEP_CLIENTE,
            cliente.MUNICIPIO_CLIENTE, cliente.UF_CLIENTE, cliente.TELEFONE_CLIENTE,
            cliente.EMAIL_CLIENTE, cliente.ID_EMPRESA, cliente.IE, cliente.BLACK_LIST,
            cliente.NOME_FANTASIA_CLIENTE, cliente.OBS_CLIENTE, cliente.TAXA_ENTREGA, id_cliente
        ))
