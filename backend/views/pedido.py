import base64
from collections import defaultdict
from datetime import datetime
from types import SimpleNamespace
from typing import List

from dateutil.relativedelta import relativedelta

from base.qBase import qBase
from infra import db
from infra.repositories.aberturaCaixaRepository import AberturaCaixaRepository
from infra.repositories.associacaoProdutoRepository import AssociacaoProdutoRepository
from infra.repositories.atendimentoComandaRepository import AtendimentoComandaRepository
from infra.repositories.clienteRepository import ClienteRepository
from infra.repositories.comboProdutoRepository import ComboProdutoRepository
from infra.repositories.doseProdutoRepository import DoseProdutoRepository
from infra.repositories.empresaRepository import EmpresaRepository
from infra.repositories.enderecoClienteRepository import EnderecoClienteRepository
from infra.repositories.estoqueRepository import EstoqueRepository
from infra.repositories.filaComandaRepository import FilaComandaRepository
from infra.repositories.financeiroRepository import FinanceiroRepository
from infra.repositories.formaPagtoRepository import FormaPagtoRepository
from infra.repositories.itemPedidoRepository import ItemPedidoRepository
from infra.repositories.mesaRepository import MesaRepository
from infra.repositories.numeroNotaRepository import NumeroNotaRepository
from infra.repositories.pedidoNFeRepository import PedidoNFeRepository
from infra.repositories.pedidoPagamentoRepository import PedidoPagamentoRepository
from infra.repositories.pedidoRepository import PedidoRepository
from infra.repositories.planoContaRepository import PlanoContaRepository
from infra.repositories.produtoRepository import ProdutoRepository
from infra.repositories.transporteRepository import TransporteRepository
from infra.repositories.tributoRepository import TributoRepository

from models.impressao_Pedido import IMPRESSAO_PEDIDO
from models.itemPedido import itemPedido
from models.pedidoPagamento import pedidoPagamento
from models.clienteEndereco import clienteEndereco
from models.conclusaoPagamento import conclusaoPagamento
from models.consumoPedido import consumoPedido
from models.dadosNFCe import dadosNFCe
from models.dadosPedido import dadosPedido
from models.dadosZe import dadosZe
from models.editPedido import editPedido, editItemPedido, editPedidoPagamento
from models.emissaoNFCe import emissaoNFCe
from models.fechamentoMesa import fechamentoMesa
from models.filtroDataHora import filtroDataHora
from models.filtroIDPagamento import filtroIDPagamento
from models.filtroNumeroPedido import filtroNumeroPedido
from models.filtroMesa import filtroMesa
from models.filtroNFCe import filtroNFCe
from models.filtroPedido import filtroPedido
from models.FORMAS_PAGTO_IMPRESSAO import FORMAS_PAGTO_IMPRESSAO
from models.itensCozinha import itensCozinha
from models.itensSelecionados import itensSelecionados
from models.itemsNFe import itemsNFe
from models.itemTributo import itemTributo
from models.listaDeEmpresa import listaDeEmpresa
from models.listaFormaPagto import listaFormaPagto
from models.listaDeMesa import listaDeMesa
from models.listaDePagamentos import listaDePagamentos
from models.listaDeTributo import listaDeTributo
from models.MesaLivre import MesaLivre
from models.NFCe_Processada import NFCe_Processada
from models.notaAutorizada import notaAutorizada
from models.novaMesa import novaMesa
from models.numeroItemPedido import numeroItemPedido
from models.pedido import pedido
from models.pedidoCliente import pedidoCliente
from models.pedidoZe import pedidoZe
from models.pagamentoPedido import pagamentoPedido
from models.preConta import preConta
from models.preContaServico import preContaServico
from models.produtoQtde import produtoQtde
from models.TOTAL_PEDIDO import TOTAL_PEDIDO

class pedidoMesa:

    def __init__(self):
        self.qBase = qBase()
        self.idPlanoPagtoFuturo = "1.0.2"

        self._pedidos = PedidoRepository()
        self._itensPedido = ItemPedidoRepository()
        self._pagamentos = PedidoPagamentoRepository()
        self._produtos = ProdutoRepository()
        self._clientes = ClienteRepository()
        self._enderecos = EnderecoClienteRepository()
        self._transportes = TransporteRepository()
        self._mesas = MesaRepository()
        self._atendimentoComanda = AtendimentoComandaRepository()
        self._combos = ComboProdutoRepository()
        self._associacoes = AssociacaoProdutoRepository()
        self._doses = DoseProdutoRepository()
        self._estoque = EstoqueRepository()
        self._aberturas = AberturaCaixaRepository()
        self._empresas = EmpresaRepository()
        self._formasPagto = FormaPagtoRepository()
        self._planoContas = PlanoContaRepository()
        self._financeiro = FinanceiroRepository()
        self._filaComanda = FilaComandaRepository()
        self._pedidoNFe = PedidoNFeRepository()
        self._tributos = TributoRepository()
        self._numerosNota = NumeroNotaRepository()

    def _parse_datetime_or_none(self, value: str):
        if value is None:
            return None

        if isinstance(value, datetime):
            return value

        texto = str(value).strip()

        if len(texto) == 0:
            return None

        formatos = [
            '%d/%m/%Y %H:%M:%S',
            '%d/%m/%Y %H:%M',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%dT%H:%M'
        ]

        for formato in formatos:
            try:
                return datetime.strptime(texto, formato)
            except Exception:
                continue

        return None

    def _get_ultimo_caixa_aberto_usuario_caixa(self) -> int:
        caixa = self._aberturas.buscar_ultimo_aberto_do_operador_caixa()

        if caixa is None:
            raise Exception('Nenhum caixa aberto para usuário com perfil de caixa')

        return int(caixa.ID_ABERTURA)

    def _get_consumidor_final(self):
        cliente = self._clientes.buscar_por_nome_exato('CONSUMIDOR FINAL')

        if cliente is None:
            raise Exception('Cliente CONSUMIDOR FINAL não encontrado')

        endereco = self._enderecos.buscar_primeiro_por_cliente(cliente.ID_CLIENTE)

        if endereco is None:
            raise Exception('Endereço do cliente CONSUMIDOR FINAL não encontrado')

        return cliente, endereco

    def _get_total_produtos_por_itens(self, numero_pedido: int) -> float:
        itens = self._itensPedido.listar_valores_totais(numero_pedido)

        total_produtos = 0.00

        try:
            total_produtos = sum(
                [float(item.VALOR_TOTAL) for item in itens if item.VALOR_TOTAL is not None]
            )
        except Exception:
            total_produtos = 0.00

        return round(total_produtos, 2)

    async def consultaConsumoMesa(self, mesa_numero: str):
        mesa = self._mesas.buscar_aberta_por_numero(str(mesa_numero))

        tem_consumo = False
        numero_pedido = 0

        if mesa is not None and mesa.NUMERO_PEDIDO is not None:
            numero_pedido = int(mesa.NUMERO_PEDIDO)

            tem_consumo = self._itensPedido.existe_para_pedido(numero_pedido)

        return {
            "TEM_CONSUMO": tem_consumo,
            "NUMERO_PEDIDO": numero_pedido if tem_consumo else 0
        }

    async def getItensPedido(self, filtro: filtroNumeroPedido):
        query = self._itensPedido.listar_com_produto_e_foto(int(filtro.NUMERO_PEDIDO))

        def parse_foto_base64(foto):
            if foto is None:
                return ''

            if isinstance(foto, memoryview):
                foto = foto.tobytes()

            if isinstance(foto, str):
                return foto

            return base64.b64encode(foto).decode('utf-8')

        retorno = []

        for row in query:
            descricao_produto = '' if row['DESCRICAO_PRODUTO'] is None else str(row['DESCRICAO_PRODUTO']).strip()
            obs_item = '' if row['OBS_ITEM'] is None else str(row['OBS_ITEM']).strip()
            produto = descricao_produto

            if len(obs_item) > 0:
                produto = f"{descricao_produto} + {obs_item}"

            retorno.append(
                {
                    'PRODUTO': produto,
                    'QTDE': float(row['QTDE']) if row['QTDE'] is not None else 0,
                    'VALOR_TOTAL': float(row['VALOR_TOTAL']) if row['VALOR_TOTAL'] is not None else 0,
                    'FOTO_PRODUTO': parse_foto_base64(row['FOTO_PRODUTO'])
                }
            )

        return retorno

    def checaConsumidorFinal(self) -> clienteEndereco:
        empresa = self._empresas.buscar_padrao()

        endereco_empresa = "ISENTO"
        numero_endereco_empresa = "SN"
        complemento_endereco_empresa = ""
        bairro_empresa = "ISENTO"
        cep_empresa = ""
        municipio_empresa = ""
        uf_empresa = ""
        telefone_empresa = "11"
        id_empresa = 1

        if empresa is not None:
            endereco_raw = (
                empresa.ENDERECO.strip()
                if isinstance(empresa.ENDERECO, str)
                else ""
            )

            if len(endereco_raw) > 0:
                partes_endereco = [item.strip() for item in endereco_raw.split(",")]

                endereco_empresa = partes_endereco[0] if len(partes_endereco[0]) > 0 else "ISENTO"

                if len(partes_endereco) > 1 and len(partes_endereco[1]) > 0:
                    numero_endereco_empresa = self.qBase.onlyNumbers(partes_endereco[1]).strip()

                if len(partes_endereco) > 2 and len(partes_endereco[2]) > 0:
                    complemento_endereco_empresa = partes_endereco[2]

                if len(numero_endereco_empresa) == 0:
                    numero_endereco_empresa = "SN"

            bairro_empresa = (
                empresa.BAIRRO.strip()
                if isinstance(empresa.BAIRRO, str) and len(empresa.BAIRRO.strip()) > 0
                else "ISENTO"
            )
            cep_empresa = "" if empresa.CEP is None else str(empresa.CEP).strip()
            municipio_empresa = "" if empresa.CIDADE is None else str(empresa.CIDADE).strip()
            uf_empresa = "" if empresa.UF is None else str(empresa.UF).strip()
            telefone_empresa = (
                "11"
                if empresa.TELEFONE is None or len(str(empresa.TELEFONE).strip()) == 0
                else str(empresa.TELEFONE).strip()
            )
            id_empresa = 1 if empresa.ID_EMPRESA is None else int(empresa.ID_EMPRESA)

        cliente = self._clientes.buscar_id_por_nome_like("CONSUMIDOR FINAL")

        if cliente is None:
            ID_CLIENTE = self._clientes.inserir_consumidor_final(
                "CONSUMIDOR FINAL", endereco_empresa, numero_endereco_empresa,
                complemento_endereco_empresa, bairro_empresa, cep_empresa, municipio_empresa,
                uf_empresa, telefone_empresa, "consumidorfinal@gmail.com", id_empresa
            )

            ID_CLIENTE = int(ID_CLIENTE)
        else:
            ID_CLIENTE = int(cliente.ID_CLIENTE)

        endereco = self._enderecos.buscar_primeiro_por_cliente(ID_CLIENTE)

        if endereco is None:
            endereco_novo = SimpleNamespace(
                ENDERECO=endereco_empresa,
                NUMERO_ENDERECO=numero_endereco_empresa,
                COMPLEMENTO_ENDERECO=complemento_endereco_empresa,
                BAIRRO=bairro_empresa,
                CEP=cep_empresa,
                MUNICIPIO=municipio_empresa,
                UF=uf_empresa,
                ID_EMPRESA=id_empresa,
                LATITUDE=0,
                LONGITUDE=0,
            )

            ID_ENDERECO = int(self._enderecos.inserir(ID_CLIENTE, endereco_novo))
        else:
            ID_ENDERECO = int(endereco.ID_ENDERECO)

        return clienteEndereco(ID_CLIENTE=ID_CLIENTE, ID_ENDERECO=ID_ENDERECO)

    async def postPedidoGarcom(self, record: pedido, itens: List[itemPedido]) -> int:
        try:
            caixa_aberto = self._get_ultimo_caixa_aberto_usuario_caixa()
            consumidor_final = self.checaConsumidorFinal()

            if not isinstance(consumidor_final, clienteEndereco):
                raise Exception('Cliente consumidor final não cadastrado')

            with db.transaction() as conn:
                cliente = self._clientes.buscar_completo_por_id(consumidor_final.ID_CLIENTE)
                endereco = self._enderecos.buscar_por_id(consumidor_final.ID_ENDERECO, conn=conn)

                if cliente is None or endereco is None:
                    raise Exception('Dados do consumidor final não encontrados')

                transporte = self._transportes.buscar_primeiro()

                if transporte is None:
                    raise Exception('Nenhum transporte cadastrado')

                id_transporte = int(transporte.ID_TRANSPORTE)

                mesa = self._mesas.buscar_aberta_por_numero(str(record.NUMERO_MESA), conn=conn)

                numero_pedido = 0
                pedido_ja_existia = False

                if mesa is not None and mesa.NUMERO_PEDIDO is not None and int(mesa.NUMERO_PEDIDO) > 0:
                    numero_pedido = int(mesa.NUMERO_PEDIDO)
                    pedido_ja_existia = True

                if numero_pedido == 0:
                    # NUMERO_VENDA é sequencial por ID_CAIXA + ORIGEM ('Mesa',
                    # igual ao gravado abaixo) — calculado aqui (server-side,
                    # dentro da transação), não aceito do payload.
                    numero_venda = self._pedidos.proximo_numero_venda(caixa_aberto, 'Mesa', conn=conn)

                    campos = {
                        'DATA_HORA': self._parse_datetime_or_none(record.DATA_HORA),
                        'DATA_ENTREGA': self._parse_datetime_or_none(record.DATA_ENTREGA),
                        'DATA_HORA_AGENDA': self._parse_datetime_or_none(record.DATA_HORA_AGENDA),
                        'TEMPO_ENTREGA': record.TEMPO_ENTREGA,
                        'TEMPO_RETIRADA_LOJA': self._parse_datetime_or_none(record.TEMPO_RETIRADA_LOJA),
                        'TEMPO_MOTOBOY_CAMINHO': self._parse_datetime_or_none(record.TEMPO_MOTOBOY_CAMINHO),
                        'ID_CLIENTE': cliente.ID_CLIENTE,
                        'ID_ENDERECO': endereco.ID_ENDERECO,
                        'CPF': cliente.CPF,
                        'IE': cliente.IE,
                        'NOME_CLIENTE': cliente.NOME_CLIENTE,
                        'ENDERECO_CLIENTE': cliente.ENDERECO_CLIENTE,
                        'BAIRRO_CLIENTE': cliente.BAIRRO_CLIENTE,
                        'TELEFONE_CLIENTE': cliente.TELEFONE_CLIENTE,
                        'LATITUDE': endereco.LATITUDE,
                        'LONGITUDE': endereco.LONGITUDE,
                        'ORIGEM': 'Mesa',
                        'ID_CAIXA': caixa_aberto,
                        # Sempre 3 (independe do que o cliente mandar): pedido de mesa
                        # nasce direto como "salvo/ativo" — nunca em rascunho/pendente.
                        'STATUS_PEDIDO': 3,
                        'NUMERO_PESSOAS': record.NUMERO_PESSOAS,
                        'NUMERO_VENDA': numero_venda,
                        'TIPO_ADICIONAL': record.TIPO_ADICIONAL,
                        'TOTAL_PRODUTOS': record.TOTAL_PRODUTOS,
                        'TROCO': record.TROCO,
                        'DESCONTO': record.DESCONTO,
                        'ADICIONAL': record.ADICIONAL,
                        'TAXA_ENTREGA': record.TAXA_ENTREGA,
                        'TOTAL_PEDIDO': record.TOTAL_PEDIDO,
                        'MOTIVO_DEVOLUCAO': record.MOTIVO_DEVOLUCAO,
                        'ID_TRANSPORTE': id_transporte,
                        'INFO_ADICIONAL': record.INFO_ADICIONAL,
                        'NUMERO_PEDIDO_ZE_DELIVERY': record.NUMERO_PEDIDO_ZE_DELIVERY,
                        'NUMERO_PEDIDO_DELIVERY': record.NUMERO_PEDIDO_DELIVERY,
                        'NUMERO_PEDIDO_LALAMOVE': record.NUMERO_PEDIDO_LALAMOVE,
                        'NUMERO_PEDIDO_IFOOD': record.NUMERO_PEDIDO_IFOOD,
                        'ID_PEDIDO_IFOOD': record.ID_PEDIDO_IFOOD,
                        'TIPO_PEDIDO_IFOOD': record.TIPO_PEDIDO_IFOOD,
                        'CODIGO_IDENTIFICACAO_IFOOD': record.CODIGO_IDENTIFICACAO_IFOOD,
                        'ORDER_NUMBER_GOOMER': record.ORDER_NUMBER_GOOMER,
                        'ID_PEDIDO_GOOMER': record.ID_PEDIDO_GOOMER,
                        'ORDER_NUMBER_WABIZ': record.ORDER_NUMBER_WABIZ,
                        'INTERNAL_KEY_WABIZ': record.INTERNAL_KEY_WABIZ,
                        'ORDER_NUMBER_RAPPI': record.ORDER_NUMBER_RAPPI,
                        'REQUEST_ID_FATTORINO': record.REQUEST_ID_FATTORINO,
                        'INTERNAL_KEY_ZION': record.INTERNAL_KEY_ZION,
                        'MOTIVO_CANCELAMENTO': record.MOTIVO_CANCELAMENTO,
                        'COMENTARIOS_AVALIACAO': record.COMENTARIOS_AVALIACAO,
                        'NOTA_AVALIACAO': record.NOTA_AVALIACAO,
                        'ORDEM_ROTEIRO': record.ORDEM_ROTEIRO,
                        'TEMPO_ATENDIMENTO_ROBO': self._parse_datetime_or_none(record.TEMPO_ATENDIMENTO_ROBO),
                        'TEMPO_ENTREGA_PEDIDO': self._parse_datetime_or_none(record.TEMPO_ENTREGA_PEDIDO),
                        'ID_PEDIDO_LOCAL': record.ID_PEDIDO_LOCAL,
                        'ID_TERMINAL': record.ID_TERMINAL,
                    }

                    numero_pedido = int(self._pedidos.inserir(campos, conn=conn))

                    if mesa is None:
                        self._mesas.inserir(str(record.NUMERO_MESA), record.NOME_MESA, numero_pedido, conn=conn)

                        mesa = self._mesas.buscar_aberta_por_numero(str(record.NUMERO_MESA), conn=conn)
                    else:
                        self._mesas.atualizar_pedido_e_nome(mesa.ID_MESA, numero_pedido, record.NOME_MESA, conn=conn)

                        mesa = self._mesas.buscar_aberta_por_id(mesa.ID_MESA, conn=conn)

                mesa_numero = str(record.NUMERO_MESA) if record.NUMERO_MESA is not None else ''
                mesa_nome = record.NOME_MESA if record.NOME_MESA is not None else ''

                if mesa is not None:
                    mesa_numero = mesa.NUMERO_MESA if mesa.NUMERO_MESA is not None else mesa_numero
                    mesa_nome = mesa.NOME_MESA if mesa.NOME_MESA is not None else mesa_nome

                for item in itens:
                    produto = self._produtos.buscar_codigo_tributo(item.ID_PRODUTO, conn=conn)

                    if produto is None:
                        raise Exception(f'Produto não encontrado para ID_PRODUTO={item.ID_PRODUTO}')

                    codigo_produto = '' if produto.CODIGO_PRODUTO is None else str(produto.CODIGO_PRODUTO)
                    id_tributo = 0 if produto.ID_TRIBUTO is None else int(produto.ID_TRIBUTO)
                    obs_item = '' if item.OBS_ITEM is None else item.OBS_ITEM

                    self._itensPedido.inserir(
                        numero_pedido, item.ID_PRODUTO, codigo_produto, item.QTDE, item.PRECO_UNITARIO,
                        item.VALOR_TOTAL, id_tributo, obs_item, item.ID_ITEM_LOCAL, item.ID_TERMINAL,
                        conn=conn
                    )

                    descricao_produto = '' if produto.DESCRICAO_PRODUTO is None else produto.DESCRICAO_PRODUTO

                    self._atendimentoComanda.inserir(
                        item.ID_PRODUTO, item.QTDE, item.PRECO_UNITARIO, numero_pedido, 1,
                        self._parse_datetime_or_none(record.DATA_HORA) or datetime.today(), id_tributo,
                        mesa_numero, obs_item, 1, 0, 0, 0, 0, descricao_produto, 1, mesa_nome,
                        conn=conn
                    )

                    self.baixaEstoque(
                        itemPedido(
                            NUMERO_ITEM=item.NUMERO_ITEM,
                            NUMERO_PEDIDO=numero_pedido,
                            ID_PRODUTO=item.ID_PRODUTO,
                            CODIGO_PRODUTO=codigo_produto,
                            QTDE=item.QTDE,
                            PRECO_UNITARIO=item.PRECO_UNITARIO,
                            VALOR_TOTAL=item.VALOR_TOTAL,
                            ID_TRIBUTO=id_tributo,
                            OBS_ITEM=obs_item,
                            ID_ITEM_LOCAL=item.ID_ITEM_LOCAL,
                            ID_TERMINAL=item.ID_TERMINAL
                        ),
                        1,
                        conn=conn
                    )

                if pedido_ja_existia and numero_pedido > 0:
                    pedido_existente = self._pedidos.buscar_por_numero(numero_pedido, conn=conn)

                    if pedido_existente is not None:
                        total_produtos = self._get_total_produtos_por_itens(numero_pedido)
                        adicional = 0.00 if pedido_existente.ADICIONAL is None else float(pedido_existente.ADICIONAL)
                        taxa_entrega = 0.00 if pedido_existente.TAXA_ENTREGA is None else float(pedido_existente.TAXA_ENTREGA)
                        desconto = 0.00 if pedido_existente.DESCONTO is None else float(pedido_existente.DESCONTO)

                        total_pedido = round((total_produtos + adicional + taxa_entrega) - desconto, 2)

                        self._pedidos.atualizar_totais_produtos(numero_pedido, total_produtos, total_pedido, conn=conn)

            return numero_pedido

        except Exception as ex:
            raise ex

    async def getDescricaoProduto(self, ID_PRODUTO) -> str:
        return self._produtos.descricao_por_id(ID_PRODUTO)

    async def deletaPagamento(self, ID_PAGAMENTO: int, conn=None):
        self._financeiro.deletar_por_numero_comanda(ID_PAGAMENTO, conn=conn)

    def baixaEstoque(self, item: itemPedido, movimento: int, conn=None) -> bool:
        comboProduto = self._combos.listar_por_produto(item.ID_PRODUTO, conn=conn)

        for combo in comboProduto:
            if not self._produtos.existe(combo.ID_PRODUTO_COMBO, conn=conn):
                continue

            self._estoque.inserir_movimento(
                combo.ID_PRODUTO_COMBO, movimento, combo.QTDE_COMBO, item.NUMERO_PEDIDO,
                combo.QTDE_COMBO, conn=conn
            )

        if len(comboProduto) > 0:
            return True

        associacaoProduto = self._associacoes.listar_por_produto(item.ID_PRODUTO, conn=conn)

        for item1 in associacaoProduto:
            if not self._produtos.existe(item1.ID_PRODUTO_ESTOQUE, conn=conn):
                continue

            self._estoque.inserir_movimento(
                item1.ID_PRODUTO_ESTOQUE, movimento, item.QTDE, item.NUMERO_PEDIDO, item.QTDE,
                conn=conn
            )

        if len(associacaoProduto) > 0:
            return True

        doseProduto = self._doses.listar_por_produto_dose(item.ID_PRODUTO, conn=conn)

        for item1 in doseProduto:
            if not self._produtos.existe(item1.ID_PRODUTO, conn=conn):
                continue

            self._estoque.inserir_movimento(
                item1.ID_PRODUTO, movimento, item1.DOSE_ML, item.NUMERO_PEDIDO, item1.DOSE_ML,
                conn=conn
            )

        if len(doseProduto) > 0:
            return True

        self._estoque.inserir_movimento(
            item.ID_PRODUTO, movimento, item.QTDE, item.NUMERO_PEDIDO, item.QTDE, conn=conn
        )

        return True

    async def cancelaPedido(self, filtro: filtroPedido):
        pedido_atual = self._pedidos.buscar_por_numero(int(filtro.FILTRO))

        if pedido_atual.STATUS_PEDIDO == 5:
            return

        with db.transaction() as conn:
            itens = self._itensPedido.listar_por_pedido(int(filtro.FILTRO), conn=conn)

            _status = pedido_atual.STATUS_PEDIDO

            self._pedidos.atualizar_status(int(filtro.FILTRO), 5, conn=conn)

            if _status == 3:
                for item in itens:
                    self.baixaEstoque(
                        itemPedido(
                            NUMERO_ITEM=item.NUMERO_ITEM,
                            NUMERO_PEDIDO=item.NUMERO_PEDIDO,
                            ID_PRODUTO=item.ID_PRODUTO,
                            CODIGO_PRODUTO=item.CODIGO_PRODUTO,
                            QTDE=item.QTDE,
                            PRECO_UNITARIO=item.PRECO_UNITARIO,
                            VALOR_TOTAL=item.VALOR_TOTAL,
                            ID_TRIBUTO=item.ID_TRIBUTO,
                            OBS_ITEM=item.OBS_ITEM,
                            ID_ITEM_LOCAL=0,
                            ID_TERMINAL=0
                        ),
                        0,
                        conn=conn,
                    )

            pagamentos = self._pagamentos.listar_por_pedido(int(filtro.FILTRO), conn=conn)

            for item in pagamentos:
                await self.deletaPagamento(item.ID_PAGAMENTO, conn=conn)

    async def despachaPedido(self, filtro: filtroPedido):
        pedido_atual = self._pedidos.buscar_por_numero(int(filtro.FILTRO))

        if pedido_atual.STATUS_PEDIDO == 1:
            return

        self._pedidos.atualizar_status(int(filtro.FILTRO), 1)

    async def finalizaPedido(self, record: pedidoCliente, conn=None):
        recPedido = self._pedidos.buscar_por_numero(record.NUMERO_PEDIDO, conn=conn)

        if recPedido.STATUS_PEDIDO == 3:
            return

        _pedido = pedidoCliente(
            NUMERO_PEDIDO=record.NUMERO_PEDIDO,
            NOME_CLIENTE=record.NOME_CLIENTE
        )

        self._pedidos.atualizar_status(record.NUMERO_PEDIDO, 3, conn=conn)

        recItems = self._itensPedido.listar_por_pedido(record.NUMERO_PEDIDO, conn=conn)

        items = [
            itemPedido(
                NUMERO_ITEM=item.NUMERO_ITEM,
                NUMERO_PEDIDO=item.NUMERO_PEDIDO,
                ID_PRODUTO=item.ID_PRODUTO,
                CODIGO_PRODUTO=item.CODIGO_PRODUTO,
                QTDE=item.QTDE,
                PRECO_UNITARIO=item.PRECO_UNITARIO,
                VALOR_TOTAL=item.VALOR_TOTAL,
                ID_TRIBUTO=item.ID_TRIBUTO,
                OBS_ITEM='',
                ID_ITEM_LOCAL=0,
                ID_TERMINAL=0
            )
            for item in recItems
        ]

        recPagamentos = self._pagamentos.listar_por_pedido(record.NUMERO_PEDIDO, conn=conn)

        pagamentos = [
            pedidoPagamento(
                ID_PAGAMENTO=item.ID_PAGAMENTO,
                NUMERO_PEDIDO=item.NUMERO_PEDIDO,
                DATA_HORA='',
                FORMA_PAGTO=item.FORMA_PAGTO,
                VALOR_PAGO=float(item.VALOR_PAGO),
                ID_CAIXA=0,
                ORIGEM='',
                ID_PAGAMENTO_LOCAL=0,
                ID_TERMINAL=0,
                CODIGO_NSU='',
                VALOR_PAGO_STONE=0,
                DATA_AUTORIZACAO='',
                BANDEIRA=''
            )
            for item in recPagamentos
        ]

        for pagamento in pagamentos:
            await self.gravaFinanceiro(
                _pedido,
                items,
                pagamento,
                conn=conn
            )

    async def gravaFinanceiro(
        self, pedido: pedido, itemsPedido: List[itemPedido], pagamento: pedidoPagamento, conn=None
        ) -> bool:
        formaPagto = self._formasPagto.buscar_por_descricao(pagamento.FORMA_PAGTO)

        if formaPagto is not None:
            if formaPagto.PAGTO_FUTURO == 1:
                await self.inserePagtoFuturo(pedido, itemsPedido, pagamento, conn=conn)

                return True

            await self.inserePagtoCartao(pedido, itemsPedido, pagamento, conn=conn)

        return True

    async def inserePagtoFuturo(
        self, pedido: pedido, itemsPedido: List[itemPedido], pagamento: pedidoPagamento, conn=None
    ) -> bool:
        if not self._planoContas.existe(self.idPlanoPagtoFuturo, conn=conn):
            self._planoContas.inserir(
                self.idPlanoPagtoFuturo, "RECEBIMENTO FUTURO", "1", 0, conn=conn
            )

        hoje = datetime.today()

        mes = hoje.month
        ano = hoje.year

        if hoje.day >= 7:
            mes = (hoje + relativedelta(months=1)).month
            ano = (hoje + relativedelta(months=1)).year

        _vencimento = datetime(ano, mes, 7, hoje.hour, hoje.minute, 0)

        self._financeiro.deletar_por_numero_comanda(pagamento.ID_PAGAMENTO, conn=conn)

        items = [
            produtoQtde(await self.getDescricaoProduto(item.ID_PRODUTO), item.QTDE)
            for item in itemsPedido
        ]

        strItems = ", ".join(
            [f"[{item.DESCRICAO_PRODUTO}, Qtde: {str(item.QTDE)}]" for item in items]
        )

        descricao = "".join(
            [
                f"Recebimento futuro {pedido.NOME_CLIENTE} - Nr. Pedido {pedido.NUMERO_PEDIDO}",
                f", ITENS: {strItems}",
            ]
        )

        if len(descricao) > 250:
            descricao = descricao[0: 250]

        self._financeiro.inserir(
            _vencimento, descricao, self.idPlanoPagtoFuturo, pagamento.VALOR_PAGO, 0,
            pagamento.VALOR_PAGO, pagamento.ID_PAGAMENTO, conn=conn
        )

        return True

    async def inserePagtoCartao(
        self, pedido: pedido, itemsPedido: List[itemPedido], pagamento: pedidoPagamento, conn=None
        ) -> bool:
        recPagamento = self._formasPagto.buscar_por_descricao(pagamento.FORMA_PAGTO)

        if recPagamento is None:
            return True

        if recPagamento.DIAS_PAGAMENTO is None:
            return True

        if recPagamento.DIAS_PAGAMENTO <= 0:
            return True

        if not self._planoContas.existe(self.idPlanoPagtoFuturo, conn=conn):
            self._planoContas.inserir(
                self.idPlanoPagtoFuturo, "RECEBIMENTO FUTURO", "1", 0, conn=conn
            )

        hoje = datetime.today()

        mes = hoje.month
        ano = hoje.year

        if hoje.day >= 7:
            mes = (hoje + relativedelta(months=1)).month
            ano = (hoje + relativedelta(months=1)).year

        _vencimento = datetime(ano, mes, 7, hoje.hour, hoje.minute, 0)

        self._financeiro.deletar_por_numero_comanda(pagamento.ID_PAGAMENTO, conn=conn)

        items = [
            produtoQtde(
                **{
                    "DESCRICAO_PRODUTO": await self.getDescricaoProduto(item.ID_PRODUTO),
                    "QTDE": item.QTDE,
                }
            )
            for item in itemsPedido
        ]

        strItems = ", ".join(
            [f"[{item.DESCRICAO_PRODUTO}, Qtde: {str(item.QTDE)}]" for item in items]
        )

        descricao = "".join(
            [
                f"Recebimento futuro {pedido.NOME_CLIENTE} - Nr. Pedido {pedido.NUMERO_PEDIDO}",
                f", ITENS: {strItems}",
            ]
        )

        if len(descricao) > 250:
            descricao = descricao[0: 250]

        percentualAbatimento = 0.00

        try:
            percentualAbatimento = float(recPagamento.TAXA_PAGAMENTO)
        except:
            pass

        valorPago = float(pagamento.VALOR_PAGO)

        valorAbatimento = round(valorPago * (percentualAbatimento / 100), 2)

        self._financeiro.inserir(
            _vencimento, descricao, self.idPlanoPagtoFuturo, valorPago, valorAbatimento,
            valorPago - valorAbatimento, pagamento.ID_PAGAMENTO, conn=conn
        )

        return True

    async def imprimePedido(self, record: pedidoCliente, impressao: IMPRESSAO_PEDIDO):
        self._filaComanda.inserir(record.NUMERO_PEDIDO, impressao.NUMERO_IMPRESSORA)

    async def copiaDadosPedido(self, filtro: filtroPedido) -> str:
        pedido_atual = self._pedidos.buscar_por_numero(int(filtro.FILTRO))
        items = self._itensPedido.listar_por_pedido(int(filtro.FILTRO))
        pagamentos = self._pagamentos.listar_por_pedido(int(filtro.FILTRO))

        dadosPedido = [
            f'Numero Zion:\t {pedido_atual.NUMERO_PEDIDO}',
            f'Numero IFood:\t {pedido_atual.NUMERO_PEDIDO_IFOOD}',
            f'Numero Zé:\t {pedido_atual.NUMERO_PEDIDO_ZE_DELIVERY}',
            f'Data e hora:\t {datetime.strftime(pedido_atual.DATA_HORA, "%d/%m/%Y %H:%M")}',
            f'Cliente:\t {pedido_atual.NOME_CLIENTE}',
            f'Endereço:\t {pedido_atual.ENDERECO_CLIENTE}',
            f'Telefone:\t {pedido_atual.TELEFONE_CLIENTE}',
            f'Itens:'
        ]

        async def getItem(item):
            retorno = [
                f'{await self.getDescricaoProduto(item.ID_PRODUTO)}',
                f'\tQtde:\t{int(item.QTDE)}',
                f'\tPreço:\t{self.qBase.currency(float(item.PRECO_UNITARIO))}',
                f'\tTotal:\t{self.qBase.currency(float(item.VALOR_TOTAL))}'
            ]

            return ''.join(retorno)

        dadosItens = [
            await getItem(item)
            for item in items
        ]

        dadosPedido.extend(dadosItens)
        dadosPedido.append('Pagamento(s)')

        dadosPagamento = [
            f'{item.FORMA_PAGTO}:\tValor:\t{self.qBase.currency(item.VALOR_PAGO)}'
            for item in pagamentos
        ]

        dadosPedido.extend(dadosPagamento)

        toCopy = '\n'.join(dadosPedido)

        return toCopy

    async def listaFormaPagto(self):
        select1 = self._formasPagto.listar_ordenado()

        lista = [
            listaFormaPagto(
                ID_FORMA = row.ID_FORMA,
                DESCRICAO_FORMA = row.DESCRICAO_FORMA
            ).model_dump_json() for row in select1]

        return self.qBase.toRoute(
            lista,
            200)

    async def getNomeTransporte(self, ID_TRANSPORTE: int) -> str:
        transporte = self._transportes.buscar_por_id(ID_TRANSPORTE)

        return transporte.NOME_TRANSPORTE if transporte is not None else ''

    @staticmethod
    def _fmt_data_hora(valor) -> str:
        if isinstance(valor, datetime):
            return valor.strftime('%d/%m/%Y %H:%M')

        return '' if valor is None else str(valor)

    def _datas_lancamento_itens(self, numero_pedido: int, items) -> dict:
        """NUMERO_ITEM -> 'dd/mm/aaaa hh:mm' do lançamento.

        tb_item_pedido não tem data/hora; quem guarda é tb_atendimento_comanda
        (uma linha por item, NUMERO_COMANDA = NUMERO_PEDIDO), mas sem chave
        ligando as duas. As duas são gravadas juntas e na mesma ordem, então
        casa por produto na ordem de gravação (NUMERO_ITEM x ID_ATENDIMENTO),
        preferindo a linha com a mesma QTDE — mesmo critério de
        enviaPedidoCozinha().

        Limitação: deletaItemPedido não remove a linha de
        tb_atendimento_comanda, então se o lançamento MAIS ANTIGO de um produto
        repetido for excluído, os seguintes desse produto passam a mostrar a
        hora do anterior. Excluir o mais recente (o caso comum) não afeta."""
        try:
            lancamentos = self._atendimentoComanda.listar_datas_por_comanda(numero_pedido)
        except Exception as ex:
            print(f'[getPedido] datas de tb_atendimento_comanda: {ex}')
            return {}

        pendentes = {}

        for lanc in lancamentos:
            pendentes.setdefault(lanc.ID_PRODUTO, []).append(lanc)

        retorno = {}

        for item in items:
            fila = pendentes.get(item.ID_PRODUTO)

            if not fila:
                continue

            escolhido = next(
                (l for l in fila if l.QTDE is not None and float(l.QTDE) == float(item.QTDE)),
                fila[0]
            )
            fila.remove(escolhido)
            retorno[item.NUMERO_ITEM] = self._fmt_data_hora(escolhido.DATA_HORA)

        return retorno

    async def getPedido(self, filtro: filtroPedido) -> editPedido:
        numeroPedido = 0

        try:
            numeroPedido = int(filtro.FILTRO)
        except:
            pass

        if numeroPedido == 0:
            raise Exception('Numero de pedido inválido')

        rec = self._pedidos.buscar_por_numero(numeroPedido)

        if rec is None:
            raise Exception('Pedido não encontrado na base do sistema')

        items = self._itensPedido.listar_por_pedido_ordenado(numeroPedido)
        datasItens = self._datas_lancamento_itens(numeroPedido, items)

        itemsPedido = [
            editItemPedido(
                NUMERO_ITEM=item.NUMERO_ITEM,
                NUMERO_PEDIDO=item.NUMERO_PEDIDO,
                ID_PRODUTO=item.ID_PRODUTO,
                ID_TRIBUTO=item.ID_TRIBUTO,
                # Só tb_produto.DESCRICAO_PRODUTO -- esse retorno é usado
                # na emissão da NFC-e (Zeus/nfceZeus.py do Mesa), e a
                # data/hora + OBS_ITEM concatenados quebravam a nota.
                DESCRICAO_PRODUTO=await self.getDescricaoProduto(item.ID_PRODUTO),
                QTDE=int(item.QTDE),
                PRECO=float(item.PRECO_UNITARIO),
                TOTAL=float(item.VALOR_TOTAL),
                DATA_HORA=datasItens.get(item.NUMERO_ITEM, '')
            )
            for item in items
        ]

        pag = self._pagamentos.listar_por_pedido(numeroPedido)

        pagamentos = [
            editPedidoPagamento(
                ID_PAGAMENTO=item.ID_PAGAMENTO,
                NUMERO_PEDIDO=item.NUMERO_PEDIDO,
                FORMA_PAGTO=item.FORMA_PAGTO,
                ID_CAIXA=item.ID_CAIXA,
                VALOR_PAGO=item.VALOR_PAGO,
                CODIGO_NSU='' if item.CODIGO_NSU is None else item.CODIGO_NSU,
                DATA_HORA=self._fmt_data_hora(item.DATA_HORA)
            )
            for item in pag
        ]

        retorno = editPedido(
            NUMERO_PEDIDO=rec.NUMERO_PEDIDO,
            ID_CLIENTE=rec.ID_CLIENTE,
            NOME_CLIENTE=rec.NOME_CLIENTE,
            ID_TRANSPORTE=0 if rec.ID_TRANSPORTE is None else rec.ID_TRANSPORTE,
            NOME_TRANSPORTE=await self.getNomeTransporte(rec.ID_TRANSPORTE),
            ORIGEM=rec.ORIGEM,
            TAXA_ENTREGA=float(rec.TAXA_ENTREGA) if rec.TAXA_ENTREGA is not None else 0.00,
            VALOR_ADICIONAL=float(rec.ADICIONAL) if rec.ADICIONAL is not None else 0.00,
            VALOR_DESCONTO=float(rec.DESCONTO) if rec.DESCONTO is not None else 0.00,
            INFO_ADICIONAL=rec.INFO_ADICIONAL,
            ID_CAIXA=rec.ID_CAIXA,
            ITEMS=itemsPedido,
            PAGAMENTOS=pagamentos,
            ID_ENDERECO=rec.ID_ENDERECO,
            TIPO_ADICIONAL=rec.TIPO_ADICIONAL
        )

        return retorno

    async def getPedidoZe(self, filtro: filtroPedido) -> pedidoZe:
        numeroPedido = 0

        try:
            numeroPedido = int(filtro.FILTRO)
        except:
            pass

        if numeroPedido == 0:
            raise Exception('Numero de pedido inválido')

        rec = self._pedidos.buscar_por_numero(numeroPedido)

        if rec is None:
            raise Exception('Pedido não encontrado na base do sistema')

        endereco = self._enderecos.buscar_por_id(rec.ID_ENDERECO)

        items = self._itensPedido.listar_por_pedido(numeroPedido)

        itemsPedido = [
            editItemPedido(
                NUMERO_ITEM=item.NUMERO_ITEM,
                NUMERO_PEDIDO=item.NUMERO_PEDIDO,
                ID_PRODUTO=item.ID_PRODUTO,
                ID_TRIBUTO=item.ID_TRIBUTO,
                DESCRICAO_PRODUTO=await self.getDescricaoProduto(item.ID_PRODUTO),
                QTDE=int(item.QTDE),
                PRECO=float(item.PRECO_UNITARIO),
                TOTAL=float(item.VALOR_TOTAL)
            )
            for item in items
        ]

        pag = self._pagamentos.listar_por_pedido(numeroPedido)

        pagamentos = [
            editPedidoPagamento(
                ID_PAGAMENTO=item.ID_PAGAMENTO,
                NUMERO_PEDIDO=item.NUMERO_PEDIDO,
                FORMA_PAGTO=item.FORMA_PAGTO,
                ID_CAIXA=item.ID_CAIXA,
                VALOR_PAGO=item.VALOR_PAGO,
                CODIGO_NSU='' if item.CODIGO_NSU is None else item.CODIGO_NSU
            )
            for item in pag
        ]

        retorno = pedidoZe(
            NUMERO_PEDIDO=rec.NUMERO_PEDIDO,
            ID_CLIENTE=rec.ID_CLIENTE,
            NOME_CLIENTE=rec.NOME_CLIENTE,
            ID_ENDERECO=rec.ID_ENDERECO,
            ENDERECO=endereco.ENDERECO if endereco.ENDERECO is not None else '',
            NUMERO_ENDERECO= endereco.NUMERO_ENDERECO if endereco.NUMERO_ENDERECO is not None else 'SN',
            COMPLEMENTO= endereco.COMPLEMENTO_ENDERECO if endereco.COMPLEMENTO_ENDERECO is not None else '',
            BAIRRO=endereco.BAIRRO if endereco.BAIRRO is not None else '',
            CEP=endereco.CEP if endereco.CEP is not None else '',
            CIDADE=endereco.MUNICIPIO if endereco.MUNICIPIO is not None else '',
            UF=endereco.UF if endereco.UF is not None else '',
            ID_TRANSPORTE=0 if rec.ID_TRANSPORTE is None else rec.ID_TRANSPORTE,
            NOME_TRANSPORTE=await self.getNomeTransporte(rec.ID_TRANSPORTE),
            ORIGEM=rec.ORIGEM,
            TAXA_ENTREGA=float(rec.TAXA_ENTREGA) if rec.TAXA_ENTREGA is not None else 0.00,
            VALOR_ADICIONAL=float(rec.ADICIONAL) if rec.ADICIONAL is not None else 0.00,
            VALOR_DESCONTO=float(rec.DESCONTO) if rec.DESCONTO is not None else 0.00,
            INFO_ADICIONAL=rec.INFO_ADICIONAL,
            ID_CAIXA=rec.ID_CAIXA,
            ITEMS=itemsPedido,
            PAGAMENTOS=pagamentos
        )

        return retorno

    async def getPedidosZe(self, filtro: filtroDataHora) -> List[pedidoZe]:
        d1 = datetime.strptime(filtro.DATA_HORA, '%d/%m/%Y')

        query = self._pedidos.listar_numeros_desde(d1, 3)

        retorno = [
            await self.getPedidoZe(
                filtroPedido(
                    FILTRO=str(item.NUMERO_PEDIDO),
                    ORIGEM='',
                    STATUS=[]
                )
            )

            for item in query
        ]

        return retorno

    async def deletaItemPedido(self, item: numeroItemPedido):
        record = self._itensPedido.buscar_por_numero_item(item.NUMERO_ITEM)

        numeroPedido = record.NUMERO_PEDIDO

        self._itensPedido.deletar_por_numero_item(item.NUMERO_ITEM)

        recItemPedido = itemPedido(
            NUMERO_ITEM=record.NUMERO_ITEM,
            NUMERO_PEDIDO=record.NUMERO_PEDIDO,
            ID_PRODUTO=record.ID_PRODUTO,
            CODIGO_PRODUTO=record.CODIGO_PRODUTO,
            QTDE=record.QTDE,
            PRECO_UNITARIO=record.PRECO_UNITARIO,
            VALOR_TOTAL=record.VALOR_TOTAL,
            ID_TRIBUTO=record.ID_TRIBUTO,
            OBS_ITEM='',
            ID_ITEM_LOCAL=0,
            ID_TERMINAL=0
        )

        self.baixaEstoque(recItemPedido, 0)

        await self.recalculaTotaisPedido(numeroPedido)

    async def get_ID_forma_pagamento(self, DESCRICAO: str) -> int:
        retorno = self._formasPagto.buscar_id_por_descricao(DESCRICAO)

        return retorno if retorno is not None else 0

    async def getTotalPedido(self, filtro: filtroNumeroPedido) -> TOTAL_PEDIDO:
        record = self._pedidos.buscar_por_numero(filtro.NUMERO_PEDIDO)

        items = self._itensPedido.listar_valores_totais(filtro.NUMERO_PEDIDO)

        somaProdutos = 0.00

        try:
            somaProdutos = sum(
                [float(item.VALOR_TOTAL) for item in items]
            )
        except:
            pass

        totalPedido = somaProdutos + float(record.TAXA_ENTREGA)

        valorAdicional = float(record.ADICIONAL)

        if record.TIPO_ADICIONAL == f'% geral':
            valorAdicional = round(
                totalPedido * (float(record.ADICIONAL) / 100),
                2)

        totalPedido += valorAdicional
        totalPedido -= float(record.DESCONTO)

        totalPedido = round(totalPedido, 2)

        retorno = TOTAL_PEDIDO(
            TOTAL_PRODUTOS=somaProdutos,
            VALOR_ADICIONAL=valorAdicional,
            VALOR_DESCONTO=float(record.DESCONTO),
            TAXA_ENTREGA=float(record.TAXA_ENTREGA),
            TOTAL_PEDIDO=totalPedido,
            TIPO_ADICIONAL=record.TIPO_ADICIONAL
        )

        return retorno

    async def getTotalItensPedido(self, filtro: filtroNumeroPedido):
        items = self._itensPedido.listar_valores_totais(filtro.NUMERO_PEDIDO)

        total_itens = 0.00

        try:
            total_itens = sum(
                [float(item.VALOR_TOTAL) for item in items if item.VALOR_TOTAL is not None]
            )
        except Exception:
            total_itens = 0.00

        total_itens = round(total_itens, 2)

        return {
            'NUMERO_PEDIDO': int(filtro.NUMERO_PEDIDO),
            'TOTAL_ITENS': total_itens,
            'TOTAL_ITENS_R$': self.qBase.currency(total_itens)
        }

    async def listaPagamentos(self, filtro: filtroNumeroPedido) -> List[pagamentoPedido]:
        query = self._pagamentos.listar_por_pedido(filtro.NUMERO_PEDIDO)

        retorno = [
            pagamentoPedido(
                NUMERO_PEDIDO=item.NUMERO_PEDIDO,
                ID_PAGAMENTO=item.ID_PAGAMENTO,
                ID_FORMA=await self.get_ID_forma_pagamento(item.FORMA_PAGTO),
                DESCRICAO_FORMA=item.FORMA_PAGTO,
                VALOR_PAGO=0.00 if item.VALOR_PAGO is None else float(item.VALOR_PAGO),
                CODIGO_AUTORIZACAO='' if item.CODIGO_NSU is None else item.CODIGO_NSU,
                BANDEIRA='' if item.BANDEIRA is None else item.BANDEIRA,
                DATA_AUTORIZACAO='' if item.DATA_AUTORIZACAO is None else datetime.strftime(item.DATA_AUTORIZACAO, '%d/%m/%Y %H:%M'),
                DATA_HORA=self._fmt_data_hora(item.DATA_HORA),
            )
            for item in query
        ]

        return retorno

    async def savePedido(self, record: dadosPedido):
        totalPedido = round(
            (record.TOTAL_PRODUTOS + float(record.TAXA_ENTREGA)),
            2
        )

        valorAdicional = float(record.ADICIONAL)

        if record.TIPO_ADICIONAL == f'% geral':
            valorAdicional = round(
                totalPedido * (float(record.ADICIONAL) / 100),
                2)

        totalPedido = round(
            (record.TOTAL_PRODUTOS + record.TAXA_ENTREGA + valorAdicional) - record.DESCONTO,
            2
        )

        qPg = self._pagamentos.listar_valores_pagos(record.NUMERO_PEDIDO)

        somaPagamentos = sum(
            [float(item.VALOR_PAGO) for item in qPg if item.VALOR_PAGO is not None]
        )

        troco = 0.00

        if somaPagamentos > totalPedido:
            troco = round(somaPagamentos - totalPedido, 2)

        self._pedidos.atualizar_dados_edicao(
            record.NUMERO_PEDIDO, record.ID_CLIENTE, record.ID_ENDERECO, record.ID_TRANSPORTE,
            record.TOTAL_PRODUTOS, record.TAXA_ENTREGA, record.ADICIONAL, record.DESCONTO,
            record.INFO_ADICIONAL, totalPedido, troco, record.TIPO_ADICIONAL
        )

        self._atendimentoComanda.atualizar_adicional_desconto(
            record.NUMERO_PEDIDO, valorAdicional, record.DESCONTO
        )

    async def recalculaTotaisPedido(self, NUMERO_PEDIDO: int):
        record = self._pedidos.buscar_por_numero(NUMERO_PEDIDO)

        items = self._itensPedido.listar_valores_totais(NUMERO_PEDIDO)

        somaProdutos = 0.00

        try:
            somaProdutos = sum(
                [float(item.VALOR_TOTAL) for item in items]
            )
        except:
            pass

        totalPedido = round(
            (somaProdutos + float(record.TAXA_ENTREGA) + float(record.ADICIONAL)) - float(record.DESCONTO),
            2
        )

        qPg = self._pagamentos.listar_valores_pagos(NUMERO_PEDIDO)

        somaPagamentos = sum(
            [float(item.VALOR_PAGO) for item in qPg if item.VALOR_PAGO is not None]
        )

        troco = 0.00

        if somaPagamentos > totalPedido:
            troco = round(somaPagamentos - totalPedido, 2)

        self._pedidos.atualizar_totais_com_troco(NUMERO_PEDIDO, somaProdutos, totalPedido, troco)

    async def addItem(self, record: itemPedido):
        produto = self._produtos.buscar_codigo_tributo(record.ID_PRODUTO)

        record.CODIGO_PRODUTO = produto.CODIGO_PRODUTO
        record.ID_TRIBUTO = produto.ID_TRIBUTO
        record.VALOR_TOTAL = round(
            record.QTDE * record.PRECO_UNITARIO,
            2
        )

        await self.gravaItensPedido(record)

        self.baixaEstoque(record, 1)

        await self.recalculaTotaisPedido(record.NUMERO_PEDIDO)

    async def gravaItensPedido(self, item: itemPedido) -> bool:
        self._itensPedido.inserir(
            item.NUMERO_PEDIDO, item.ID_PRODUTO, item.CODIGO_PRODUTO, item.QTDE,
            item.PRECO_UNITARIO, item.VALOR_TOTAL, item.ID_TRIBUTO, item.OBS_ITEM,
            item.ID_ITEM_LOCAL, item.ID_TERMINAL
        )

        descricaoProduto = await self.getDescricaoProduto(item.ID_PRODUTO)

        mesa = self._mesas.buscar_aberta_por_pedido(item.NUMERO_PEDIDO)

        self._atendimentoComanda.inserir(
            item.ID_PRODUTO, item.QTDE, item.PRECO_UNITARIO, item.NUMERO_PEDIDO, 1,
            datetime.today(), item.ID_TRIBUTO, mesa.NUMERO_MESA if mesa is not None else '',
            "", 0, 0, 0, 0, 0, descricaoProduto, 0, mesa.NOME_MESA if mesa is not None else ''
        )

    async def deleteItemPagamento(self, filtro: filtroIDPagamento):
        rec = self._pagamentos.buscar_por_id(filtro.ID_PAGAMENTO)
        numeroPedido = rec.NUMERO_PEDIDO

        self._pagamentos.deletar_por_id(filtro.ID_PAGAMENTO)

        await self.recalculaTotaisPedido(numeroPedido)

    async def addItemPagamento(self, dados: pagamentoPedido):
        pedido_atual = self._pedidos.buscar_por_numero(dados.NUMERO_PEDIDO)

        # DATA_HORA = momento do lançamento do pagamento (antes gravava a
        # DATA_HORA do pedido) — exibido na aba Pagamento.
        self._pagamentos.inserir(
            dados.NUMERO_PEDIDO, datetime.now(), dados.DESCRICAO_FORMA, dados.VALOR_PAGO,
            pedido_atual.ID_CAIXA, pedido_atual.ORIGEM, dados.CODIGO_AUTORIZACAO,
            dados.VALOR_PAGO if len(dados.CODIGO_AUTORIZACAO) > 0 else 0.00,
            datetime.strptime(dados.DATA_AUTORIZACAO, '%d/%m/%Y %H:%M'), dados.BANDEIRA
        )

        await self.recalculaTotaisPedido(dados.NUMERO_PEDIDO)

    async def concluiPagamento(self, dados: conclusaoPagamento):
        # Correção (24/08/2026): o comportamento original fechava a mesa
        # (MESA_FECHADA=1) sempre que este endpoint era chamado, sem checar
        # se o valor pago cobria o total do pedido — reportado pelo usuário
        # como bug de fechar mesa com pagamento parcial. Agora só fecha se a
        # soma dos pagamentos já cobrir o total calculado do pedido.
        total = await self.getTotalPedido(filtroNumeroPedido(NUMERO_PEDIDO=dados.NUMERO_PEDIDO))
        pagamentos = self._pagamentos.listar_valores_pagos(dados.NUMERO_PEDIDO)

        soma_pago = round(
            sum(float(item.VALOR_PAGO) for item in pagamentos if item.VALOR_PAGO is not None),
            2
        )

        pagamento_completo = soma_pago >= round(total.TOTAL_PEDIDO, 2)

        with db.transaction() as conn:
            if pagamento_completo:
                self._mesas.atualizar_fechada_por_pedido(dados.NUMERO_PEDIDO, conn=conn)

            if dados.IMPRESSAO == True:
                self._filaComanda.inserir(dados.NUMERO_PEDIDO, dados.NUMERO_IMPRESSORA, conn=conn)

            if dados.FISCAL == True:
                empresa = self._empresas.buscar_id_serie(conn=conn)

                self._pedidoNFe.inserir(
                    dados.NUMERO_PEDIDO, empresa.SERIE_NFCE, 1, 1, '', conn=conn
                )

    async def gravaFechamentoMesa(self, dados: fechamentoMesa):
        with db.transaction() as conn:
            pedido_atual = self._pedidos.buscar_por_numero(dados.NUMERO_PEDIDO, conn=conn)

            if pedido_atual is None:
                raise Exception(f'Pedido {dados.NUMERO_PEDIDO} nao encontrado')

            total_produtos = self._get_total_produtos_por_itens(dados.NUMERO_PEDIDO)
            taxa_entrega = 0 if pedido_atual.TAXA_ENTREGA is None else float(pedido_atual.TAXA_ENTREGA)
            desconto = 0 if pedido_atual.DESCONTO is None else float(pedido_atual.DESCONTO)
            adicional = 0 if dados.TAXA_SERVICO is None else float(dados.TAXA_SERVICO)

            total_pedido = round((total_produtos + adicional + taxa_entrega) - desconto, 2)
            pagamentos = [] if dados.PAGAMENTOS is None else dados.PAGAMENTOS
            total_pagamentos = round(
                sum(
                    [float(item.VALOR_PAGO) for item in pagamentos if item.VALOR_PAGO is not None]
                ),
                2
            )

            troco = 0.00

            if total_pagamentos > total_pedido:
                troco = round(total_pagamentos - total_pedido, 2)

            self._pedidos.atualizar_fechamento_mesa(
                dados.NUMERO_PEDIDO, total_produtos, adicional, dados.NUMERO_PESSOAS, total_pedido,
                troco, conn=conn
            )

            # Os pagamentos são apagados e regravados: preserva a DATA_HORA de
            # lançamento dos que já existiam (por ID_PAGAMENTO); os novos
            # usam a DATA_HORA enviada ou, sem ela, a hora atual.
            datas_existentes = {
                p.ID_PAGAMENTO: p.DATA_HORA
                for p in self._pagamentos.listar_por_pedido(dados.NUMERO_PEDIDO, conn=conn)
            }

            self._pagamentos.deletar_por_pedido(dados.NUMERO_PEDIDO, conn=conn)

            agora = datetime.now()

            for pagamento in pagamentos:
                data_hora = (
                    datas_existentes.get(pagamento.ID_PAGAMENTO)
                    or self._parse_datetime_or_none(pagamento.DATA_HORA)
                    or agora
                )
                valor_pago = 0 if pagamento.VALOR_PAGO is None else float(pagamento.VALOR_PAGO)
                codigo_nsu = '' if pagamento.CODIGO_NSU is None else str(pagamento.CODIGO_NSU)
                valor_pago_stone = 0 if pagamento.VALOR_PAGO_STONE is None else float(pagamento.VALOR_PAGO_STONE)

                if valor_pago_stone == 0 and len(codigo_nsu) > 0:
                    valor_pago_stone = valor_pago

                self._pagamentos.inserir(
                    dados.NUMERO_PEDIDO, data_hora, pagamento.FORMA_PAGTO, valor_pago,
                    pedido_atual.ID_CAIXA, pedido_atual.ORIGEM, codigo_nsu, valor_pago_stone,
                    self._parse_datetime_or_none(pagamento.DATA_AUTORIZACAO),
                    '' if pagamento.BANDEIRA is None else pagamento.BANDEIRA,
                    conn=conn
                )

            self._mesas.atualizar_fechada_por_pedido(dados.NUMERO_PEDIDO, conn=conn)

            await self.finalizaPedido(
                pedidoCliente(
                    NUMERO_PEDIDO=dados.NUMERO_PEDIDO,
                    NOME_CLIENTE='' if pedido_atual.NOME_CLIENTE is None else pedido_atual.NOME_CLIENTE
                ),
                conn=conn
            )

    async def emiteNFCe(self, dados: emissaoNFCe):
        existingQueue = self._pedidoNFe.listar_por_pedido_e_status(dados.NUMERO_PEDIDO, 0)

        if len(existingQueue) > 0:
            return

        if len(dados.CPF) > 0:
            self._pedidos.atualizar_cpf(dados.NUMERO_PEDIDO, dados.CPF)

        empresa = self._empresas.buscar_id_serie()

        self._pedidoNFe.inserir(
            dados.NUMERO_PEDIDO, empresa.SERIE_NFCE, 1, empresa.ID_EMPRESA, 0
        )

    async def checaEmissaoNFCe(self, filtro: filtroNumeroPedido) -> NFCe_Processada:
        query = self._pedidoNFe.listar_por_pedido_e_status_in(filtro.NUMERO_PEDIDO, (10, 2))

        autorizado = list(
            filter(lambda e: e.PROCESSADO == 10, query)
            )

        recusada = list(
            filter(lambda e: e.PROCESSADO == 2, query)
            )

        if len(autorizado) > 0:
            rec = autorizado[0]

            dataAutorizacao = datetime.strftime(
                rec.DATA_AUTORIZACAO_NFCE, "%d/%m/%Y %H:%M"
            ) if isinstance(rec.DATA_AUTORIZACAO_NFCE, datetime) else ''

            return NFCe_Processada(
                NUMERO_PEDIDO=rec.NUMERO_PEDIDO,
                NUMERO_NF = rec.NUMERO_NF,
                PROTOCOLO_AUTORIZACAO=rec.PROTOCOLO_AUTORIZACAO,
                DATA_AUTORIZACAO=dataAutorizacao,
                MENSAGEM=rec.RESPOSTA_SEFAZ
            )

        if len(recusada) > 0:
            rec = recusada[0]

            return NFCe_Processada(
                NUMERO_PEDIDO=rec.NUMERO_PEDIDO,
                NUMERO_NF = rec.NUMERO_NF,
                PROTOCOLO_AUTORIZACAO='',
                DATA_AUTORIZACAO='',
                MENSAGEM=rec.RESPOSTA_SEFAZ
            )

        return NFCe_Processada(
            NUMERO_PEDIDO=filtro.NUMERO_PEDIDO,
            NUMERO_NF = 0,
            PROTOCOLO_AUTORIZACAO='',
            DATA_AUTORIZACAO='',
            MENSAGEM='Aguardando resposta'
        )

    # ---------------------------------------------------- emissão via Zeus
    # getNumeroNFCe/getNFCe/finalizaNFCe_V2: usados pelo Zeus/nfceZeus.py do
    # frontend (emissão local de NFC-e, via pythonnet/DFe.NET, direto pro
    # SEFAZ) — fluxo novo, independente do antigo (emiteNFCe/
    # checaEmissaoNFCe acima, que grava PROCESSADO=0/1 pro app C# vigiar).
    # Numeração controlada por tb_numero_nota (separada de
    # tb_empresa.NUMERO_NFCE, usado pelo fluxo antigo).

    async def atualizaCpfNFCe(self, dados: emissaoNFCe):
        # Usado pela aba manual de emissão (views/mesa.py: emiteNFCe()) —
        # só grava o CPF informado na hora, sem os efeitos colaterais do
        # emiteNFCe() antigo (que gravava PROCESSADO=0/1 pro app C# vigiar).
        # A emissão em si continua com emiteNFCe_Zeus -> getNFCe, que lê o
        # CPF direto do pedido.
        if len(dados.CPF) > 0:
            self._pedidos.atualizar_cpf(dados.NUMERO_PEDIDO, dados.CPF)

    async def getNumeroNFCe(self, serie_nf: str) -> int:
        query = self._numerosNota.buscar_por_serie(serie_nf)

        if not any(query):
            self._numerosNota.inserir(serie_nf)

            return 1

        return query[0].NUMERO_NF + 1

    async def getNFCe(self, filtro: filtroNFCe) -> List[dadosNFCe]:
        pedido = self._pedidos.buscar_por_numero(filtro.NUMERO_PEDIDO)

        if pedido is None:
            raise Exception(f'Pedido {filtro.NUMERO_PEDIDO} não encontrado')

        itemsPedido = self._itensPedido.listar_por_pedido(filtro.NUMERO_PEDIDO)

        if not itemsPedido:
            raise Exception(f'Pedido {filtro.NUMERO_PEDIDO} não tem itens')

        pedidoNFe = self._pedidoNFe.listar_por_pedido_e_status(filtro.NUMERO_PEDIDO, 10)
        recNF = pedidoNFe[0] if pedidoNFe else None

        dadosEmpresa = self._empresas.buscar_padrao()
        dadosCliente = self._clientes.buscar_completo_por_id(pedido.ID_CLIENTE) if pedido.ID_CLIENTE else None
        dadosEndereco = self._enderecos.buscar_por_id(pedido.ID_ENDERECO) if pedido.ID_ENDERECO else None

        logradouroEmitente = (dadosEmpresa.ENDERECO or '').split(',')
        enderecoEmitente = logradouroEmitente[0].strip()
        numeroEnderecoEmitente = self.qBase.onlyNumbers(logradouroEmitente[1]).strip() if len(logradouroEmitente) > 1 else ''

        if len(numeroEnderecoEmitente) == 0:
            numeroEnderecoEmitente = 'SN'

        endereco = dadosEndereco.ENDERECO if dadosEndereco and dadosEndereco.ENDERECO else dadosEmpresa.ENDERECO
        numeroEndereco = dadosEndereco.NUMERO_ENDERECO if dadosEndereco and dadosEndereco.ENDERECO else ''
        bairro = dadosEndereco.BAIRRO if dadosEndereco and dadosEndereco.ENDERECO else dadosEmpresa.BAIRRO
        cidade = dadosEndereco.MUNICIPIO if dadosEndereco and dadosEndereco.ENDERECO else dadosEmpresa.CIDADE
        cep = dadosEndereco.CEP if dadosEndereco and dadosEndereco.CEP else dadosEmpresa.CEP

        _endereco = self.qBase.cleanSpecialChars(f'{endereco or ""}, {numeroEndereco or ""}'.strip(', '))
        _bairro = self.qBase.cleanSpecialChars(bairro or '')
        _cidade = self.qBase.cleanSpecialChars(cidade or dadosEmpresa.CIDADE)

        nomeCliente = (pedido.NOME_CLIENTE or (dadosCliente.NOME_CLIENTE if dadosCliente else '') or '')[:60]

        if len(nomeCliente.strip()) < 6:
            nomeCliente = nomeCliente.rjust(6, '0')

        CPF = pedido.CPF or (dadosCliente.CPF if dadosCliente else '') or ''

        formasPagamento = [
            FORMAS_PAGTO_IMPRESSAO(
                DESCRICAO=item.FORMA_PAGTO, VALOR=self.qBase.currency(item.VALOR_PAGO)
            )
            for item in self._pagamentos.listar_por_pedido(filtro.NUMERO_PEDIDO)
        ]

        TOTAL_QTDE = sum(int(item.QTDE) for item in itemsPedido)
        DESCONTO = float(pedido.DESCONTO) if pedido.DESCONTO else 0.0
        TOTAL_VALOR = (float(pedido.TOTAL_PEDIDO) if pedido.TOTAL_PEDIDO else 0.0) - DESCONTO
        TROCO = float(pedido.TROCO) if pedido.TROCO else 0.0

        if DESCONTO >= (pedido.TOTAL_PEDIDO or 0):
            DESCONTO = 0.0

        maxNF = await self.getNumeroNFCe(str(filtro.SERIE_NF))

        # Destinatário da NFC-e é sempre do mesmo município do emitente
        # (venda de balcão) — usa direto o IBGE já cadastrado em
        # tb_empresa, sem depender de um MunicipioRepository (que não
        # existe aqui; só seria necessário pra NF-e modelo 55, fora do
        # escopo deste fluxo).
        codigoIbgeEmitente = dadosEmpresa.CODIGO_MUNICIPIO_IBGE

        items = sorted(itemsPedido, key=lambda e: e.NUMERO_ITEM)

        retorno = []

        for item in items:
            produto = self._produtos.buscar_resumo_por_id(item.ID_PRODUTO)
            tributo = self._tributos.buscar_por_id(item.ID_TRIBUTO)

            if tributo is None:
                raise Exception(
                    f'Item {item.NUMERO_ITEM} (produto {item.ID_PRODUTO}) sem tributo '
                    'cadastrado — não é possível emitir a NFC-e.'
                )

            descricaoProduto = self.qBase.cleanSpecialChars(produto.DESCRICAO_PRODUTO)[:120]

            _tr = self._transportes.buscar_por_id(pedido.ID_TRANSPORTE) if pedido.ID_TRANSPORTE else None

            if _tr is None:
                _tr = self._transportes.buscar_primeiro()

            retorno.append(dadosNFCe(
                NUMERO_COMANDA=pedido.NUMERO_PEDIDO,
                CPF=self.qBase.onlyNumbers(CPF) if CPF else 'ISENTO',
                IE='' if not dadosCliente or dadosCliente.IE is None else self.qBase.onlyNumbers(dadosCliente.IE),
                DATA_HORA=datetime.strftime(datetime.now(), '%d/%m/%Y %H:%M'),
                NOME_CLIENTE=nomeCliente.strip(),
                ENDERECO=_endereco,
                BAIRRO=_bairro,
                CIDADE=_cidade,
                FORMA_PAGTO=formasPagamento,
                NCM=tributo.NCM,
                CFOP=tributo.CFOP,
                NATUREZA_OPERACAO='VENDA DE MERCADORIA',
                CODIGO_PRODUTO='',
                PRODUTO=descricaoProduto,
                QTDE=int(item.QTDE),
                PRECO=float(item.PRECO_UNITARIO),
                TOTAL=int(item.QTDE) * float(item.PRECO_UNITARIO),
                DESCONTO=DESCONTO,
                TOTAL_QTDE=TOTAL_QTDE,
                TOTAL_VALOR=TOTAL_VALOR,
                TROCO=TROCO,
                COMENTARIOS=pedido.INFO_ADICIONAL or '',
                TELEFONE=pedido.TELEFONE_CLIENTE or '',
                ID_EMPRESA=dadosEmpresa.ID_EMPRESA,
                NUMERO_NF=maxNF,
                SERIE_NF=str(filtro.SERIE_NF),
                CNPJ_EMITENTE=self.qBase.onlyNumbers(dadosEmpresa.CNPJ),
                SERIAL_PROTOCOLO=dadosEmpresa.SERIAL_PROTOCOLO or '',
                PROTOCOLO=recNF.PROTOCOLO_AUTORIZACAO if recNF is not None else '',
                NOME_EMITENTE=dadosEmpresa.RAZAO_SOCIAL,
                NOME_FANTASIA_EMITENTE=dadosEmpresa.NOME_FANTASIA,
                IE_EMITENTE=dadosEmpresa.IE,
                ENDERECO_EMITENTE=enderecoEmitente,
                BAIRRO_EMITENTE=(dadosEmpresa.BAIRRO or '').strip(),
                CEP_EMITENTE=self.qBase.onlyNumbers(dadosEmpresa.CEP),
                CIDADE_EMITENTE=(dadosEmpresa.CIDADE or '').strip(),
                UF_EMITENTE=dadosEmpresa.UF,
                CRT_EMITENTE=dadosEmpresa.CRT,
                TELEFONE_EMITENTE=(dadosEmpresa.TELEFONE or '').strip(),
                NUMERO_ENDERECO=numeroEnderecoEmitente,
                UF=dadosEmpresa.UF,
                CEP=cep,
                EMAIL_CLIENTE=(dadosCliente.EMAIL_CLIENTE if dadosCliente else '') or '',
                ENDERECO_TRANSPORTE=self.qBase.cleanSpecialChars(_tr.ENDERECO or '') if _tr else '',
                UF_TRANSPORTE=_tr.UF if _tr else '',
                IE_TRANSPORTE=self.qBase.onlyNumbers(_tr.IE) if _tr and _tr.IE else '',
                CNPJ_TRANSPORTE=self.qBase.onlyNumbers(_tr.CNPJ) if _tr and _tr.CNPJ else '',
                CIDADE_TRANSPORTE=self.qBase.cleanSpecialChars(_tr.CIDADE or '') if _tr else '',
                NOME_FANTASIA_TRANSPORTE=self.qBase.cleanSpecialChars(_tr.NOME_TRANSPORTE or '') if _tr else '',
                NOME_TRANSPORTE=self.qBase.cleanSpecialChars(_tr.NOME_TRANSPORTE or '') if _tr else '',
                XML=recNF.XML_NOTA if recNF is not None else '',
                CHAVE=recNF.CHAVE_ACESSO_NF if recNF is not None else '',
                CODIGO_IBGE_EMITENTE=codigoIbgeEmitente,
                CODIGO_IBGE_DESTINATARIO=codigoIbgeEmitente,
                DATA_AUTORIZACAO_NFCE='',
                ASSINATURA_NFCE='',
                CST=tributo.CST,
                ALIQ_ICMS=tributo.ALIQ_ICMS,
                ALIQ_INTERNA_ICMS=tributo.ALIQ_INTERNA_ICMS,
                MODO_BASE_CALCULO_ICMS_ST=tributo.MODO_BASE_CALCULO_ICMS_ST,
                IVA=tributo.IVA,
                CST_IPI=tributo.CST_IPI or '',
                ALIQ_IPI=tributo.ALIQ_IPI or 0.0,
                CST_PIS=tributo.CST_PIS,
                ALIQ_PIS=tributo.ALIQ_PIS,
                CST_COFINS=tributo.CST_COFINS,
                ALIQ_COFINS=tributo.ALIQ_COFINS,
                CEST='' if tributo.CEST is None else tributo.CEST,
                CBS=0.0,
                IBS=0.0,
                ISERV=0.0,
                FATURAR_TAXA_ENTREGA=int(dadosEmpresa.FATURAR_TAXA_ENTREGA or 0),
                pFCP=0.0 if tributo.PERCENTUAL_FCP is None else float(tributo.PERCENTUAL_FCP),
                GERAR_DANFE=0,
                DADOS_ADICIONAIS=pedido.INFO_ADICIONAL or '',
                DEVOLUCAO=False,
                CHAVE_NF_DEVOLUCAO='',
                TAXA_ENTREGA=0.0 if int(dadosEmpresa.FATURAR_TAXA_ENTREGA or 0) == 0 else float(pedido.TAXA_ENTREGA or 0),
                vBCSTRet=0.0,
                vICMSRet=0.0,
                pST=tributo.ALIQ_ICMS,
                ID_TRANSPORTE=int(pedido.ID_TRANSPORTE) if pedido.ID_TRANSPORTE is not None else (_tr.ID_TRANSPORTE if _tr else 0),
                ID_PRODUTO=int(item.ID_PRODUTO),
                ID_TRIBUTO=int(item.ID_TRIBUTO),
            ))

        return retorno

    async def finalizaNFCe_V2(self, nota: notaAutorizada):
        with db.transaction() as conn:
            self._pedidoNFe.inserir(
                numero_pedido=nota.NUMERO_PEDIDO,
                serie_nf=nota.SERIE_NF,
                processado=10,
                id_empresa=1,
                id_terminal=0,
                numero_nf=nota.NUMERO_NF,
                chave_acesso_nf=nota.CHAVE_ACESSO,
                protocolo_autorizacao=nota.PROTOCOLO_AUTORIZACAO,
                xml_nota=nota.XML_AUTORIZADO,
                conn=conn,
            )

            self._numerosNota.atualizar_numero(str(nota.SERIE_NF), nota.NUMERO_NF, conn=conn)

    async def listaEmpresa(self) -> List[listaDeEmpresa]:
        empresa = self._empresas.buscar_padrao()

        query = [empresa] if empresa is not None else []

        retorno = [
            listaDeEmpresa(
                ID_EMPRESA=item.ID_EMPRESA,
                NOME_FANTASIA= '' if item.NOME_FANTASIA is None else item.NOME_FANTASIA,
                CNPJ=item.CNPJ,
                MERCHANT_ID_IFOOD= '' if item.MERCHANT_ID_IFOOD is None else item.MERCHANT_ID_IFOOD
            )
            for item in query
        ]

        return retorno

    async def atualizaMerchantID(self, record: listaDeEmpresa):
        self._empresas.atualizar_merchant_id_ifood(record.ID_EMPRESA, record.MERCHANT_ID_IFOOD)

    async def getLoginZe(self) -> dadosZe:
        empresa = self._empresas.buscar_padrao()

        retorno = dadosZe(
            EMAIL='',
            SENHA=''
        )

        if empresa is not None and empresa.EMAIL_LOGIN_ZE is not None and len(empresa.EMAIL_LOGIN_ZE) > 0:
            return dadosZe(EMAIL=empresa.EMAIL_LOGIN_ZE, SENHA=empresa.SENHA_LOGIN_ZE)

        return retorno

    async def atualizaDadosZe(self, dados: dadosZe):
        self._empresas.atualizar_login_ze(dados.EMAIL, dados.SENHA)

    async def listaMesas(self, filtro: filtroMesa) -> List[listaDeMesa]:
        origem = 'Mesa'

        isNumeric = len(filtro.FILTRO) == len(self.qBase.onlyNumbers(filtro.FILTRO)) and len(filtro.FILTRO) > 0

        mesas = self._mesas.listar_abertas(
            numero_pedido=int(filtro.FILTRO) if isNumeric else None,
            nome_like=filtro.FILTRO if not isNumeric else ""
        )

        if len(mesas) == 0:
            return []

        numeroPedidos = sorted(
            {
                int(item.NUMERO_PEDIDO)
                for item in mesas
                if item.NUMERO_PEDIDO is not None and int(item.NUMERO_PEDIDO) > 0
            }
        )

        if len(numeroPedidos) == 0:
            return [await self.getMesaAberta(item) for item in mesas]

        pedidos = self._pedidos.listar_por_numeros_e_origem(numeroPedidos, origem)

        pedidosPorNumero = {int(item.NUMERO_PEDIDO): item for item in pedidos}

        if len(pedidosPorNumero) == 0:
            return [await self.getMesaAberta(item) for item in mesas]

        numeroPedidosValidos = list(pedidosPorNumero.keys())

        pagamentosPorPedido = defaultdict(list)
        valorPagoPorPedido = defaultdict(float)

        pagamentos = self._pagamentos.listar_por_pedidos(numeroPedidosValidos)

        for pagamento in pagamentos:
            numeroPedido = int(pagamento.NUMERO_PEDIDO)
            valorPago = 0.00 if pagamento.VALOR_PAGO is None else float(pagamento.VALOR_PAGO)
            pagamentosPorPedido[numeroPedido].append(
                f'{pagamento.FORMA_PAGTO}: {self.qBase.currency(valorPago)}'
            )
            valorPagoPorPedido[numeroPedido] += valorPago

        itensPorPedido = defaultdict(list)
        somaProdutosPorPedido = defaultdict(float)

        itens = self._itensPedido.listar_com_produto_por_pedidos(numeroPedidosValidos)

        for item in itens:
            numeroPedido = int(item.NUMERO_PEDIDO)

            qtde = 0.00 if item.QTDE is None else float(item.QTDE)
            qtdeTexto = str(int(qtde)) if qtde.is_integer() else str(qtde)

            descricaoProduto = '' if item.DESCRICAO_PRODUTO is None else item.DESCRICAO_PRODUTO
            itensPorPedido[numeroPedido].append(f'{qtdeTexto}x {descricaoProduto}')

            if item.VALOR_TOTAL is not None:
                somaProdutosPorPedido[numeroPedido] += float(item.VALOR_TOTAL)

        retorno = []

        for mesa in mesas:
            numeroPedidoMesa = 0 if mesa.NUMERO_PEDIDO is None else int(mesa.NUMERO_PEDIDO)
            pedido_atual = pedidosPorNumero.get(numeroPedidoMesa)

            if pedido_atual is None:
                retorno.append(await self.getMesaAberta(mesa))
                continue

            somaProdutos = somaProdutosPorPedido[numeroPedidoMesa]
            taxaEntrega = 0.00 if pedido_atual.TAXA_ENTREGA is None else float(pedido_atual.TAXA_ENTREGA)
            desconto = 0.00 if pedido_atual.DESCONTO is None else float(pedido_atual.DESCONTO)
            adicional = 0.00 if pedido_atual.ADICIONAL is None else float(pedido_atual.ADICIONAL)

            valorAdicional = adicional

            if pedido_atual.TIPO_ADICIONAL == '% geral':
                valorAdicional = round((somaProdutos + taxaEntrega) * (adicional / 100), 2)

            totalPedido = round((somaProdutos + taxaEntrega + valorAdicional) - desconto, 2)

            retorno.append(
                listaDeMesa(
                    NUMERO_PEDIDO=pedido_atual.NUMERO_PEDIDO,
                    MESA=int(mesa.NUMERO_MESA),
                    DATA_HORA=datetime.strftime(pedido_atual.DATA_HORA, '%d/%m/%Y %H:%M'),
                    NOME_MESA=mesa.NOME_MESA,
                    ORIGEM=pedido_atual.ORIGEM,
                    MESA_FECHADA=0,
                    TOTAL_PEDIDO=totalPedido,
                    TOTAL_PAGO=valorPagoPorPedido[numeroPedidoMesa],
                    ID_CAIXA=0 if pedido_atual.ID_CAIXA is None else pedido_atual.ID_CAIXA,
                    VALOR_ADICIONAL=valorAdicional,
                    PAGAMENTOS='\n'.join(pagamentosPorPedido[numeroPedidoMesa]),
                    DESCONTO=desconto,
                    ITENS=itensPorPedido[numeroPedidoMesa]
                )
            )

        return retorno

    async def getMesaAberta(self, itemMesa: any) -> listaDeMesa:
        return listaDeMesa(
            NUMERO_PEDIDO=0,
            MESA=int(itemMesa.NUMERO_MESA),
            DATA_HORA='',
            NOME_MESA=itemMesa.NOME_MESA,
            ORIGEM='Mesa',
            MESA_FECHADA=0,
            TOTAL_PEDIDO=0,
            TOTAL_PAGO=0,
            ID_CAIXA=0,
            VALOR_ADICIONAL=0,
            PAGAMENTOS='',
            DESCONTO=0,
            ITENS=[]
        )

    async def getMesaPreenchida(self, pedido: List) -> listaDeMesa:
        retorno = None
        rec = pedido[0]

        mesa = self._mesas.buscar_aberta_por_pedido(rec.NUMERO_PEDIDO)
        atendimento = self._atendimentoComanda.listar_por_comanda(rec.NUMERO_PEDIDO)

        if len(atendimento) == 0 and mesa is not None:
            retorno = listaDeMesa(
                NUMERO_PEDIDO=rec.NUMERO_PEDIDO,
                MESA=int(mesa.NUMERO_MESA),
                DATA_HORA=datetime.strftime(rec.DATA_HORA, '%d/%m/%Y %H:%M'),
                NOME_MESA=mesa.NOME_MESA,
                ORIGEM='Mesa',
                MESA_FECHADA=0,
                TOTAL_PEDIDO=0,
                TOTAL_PAGO=0,
                ID_CAIXA=rec.ID_CAIXA,
                VALOR_ADICIONAL=0,
                PAGAMENTOS='',
                DESCONTO=0,
                ITENS=[]
            )

            return retorno

        pagamento = self._pagamentos.listar_por_pedido(rec.NUMERO_PEDIDO)

        valorPago = sum(
            [float(item.VALOR_PAGO) for item in pagamento]
        )

        pagamentos = [
            f'{item.FORMA_PAGTO}: {self.qBase.currency(float(item.VALOR_PAGO))}' for item in pagamento
        ]

        itens = [
            f'{int(item.QTDE)}x {item.DESCRICAO_PRODUTO}' for item in atendimento
        ]

        total = await self.getTotalPedido(
            filtroNumeroPedido(
                NUMERO_PEDIDO=rec.NUMERO_PEDIDO
            )
        )

        if mesa is not None:
            retorno = listaDeMesa(
                NUMERO_PEDIDO=rec.NUMERO_PEDIDO,
                MESA=mesa.NUMERO_MESA,
                DATA_HORA=datetime.strftime(rec.DATA_HORA, '%d/%m/%Y %H:%M'),
                NOME_MESA=mesa.NOME_MESA,
                ORIGEM=rec.ORIGEM,
                MESA_FECHADA=0,
                TOTAL_PEDIDO=total.TOTAL_PEDIDO,
                TOTAL_PAGO=valorPago,
                ID_CAIXA=rec.ID_CAIXA,
                VALOR_ADICIONAL=total.VALOR_ADICIONAL,
                PAGAMENTOS='\n'.join(pagamentos),
                DESCONTO=total.VALOR_DESCONTO,
                ITENS=itens
            )

        return retorno

    async def getMesasLivres(self) -> List[MesaLivre]:
        mesa = self._mesas.listar_abertas()

        mesasLivres = [int(item.NUMERO_MESA) for item in mesa]

        lista = list(range(1, 61))

        return [
            MesaLivre(MESA=item)
            for item in lista
            if item not in mesasLivres
            ]

    def abreNovaMesa(self, record: novaMesa):
        query = self._mesas.buscar_aberta_por_numero(str(record.MESA))

        if query is not None:
            raise Exception(f'Mesa {record.MESA} está em uso')

        self._mesas.inserir(str(record.MESA), record.NOME_MESA, record.NUMERO_PEDIDO)

        retorno = self._mesas.buscar_aberta_por_pedido(record.NUMERO_PEDIDO)

        return retorno

    async def cancelaAberturaMesa(self, dados: filtroMesa):
        mesa = self._mesas.buscar_aberta_por_numero(dados.FILTRO)

        if mesa is None:
            return

        if mesa.NUMERO_PEDIDO > 0:
            return

        self._mesas.deletar_aberta_por_numero_mesa(dados.FILTRO)

    async def getTransporte(self) -> int:
        transporte = self._transportes.buscar_primeiro()

        if transporte is None:
            return None

        return int(transporte.ID_TRANSPORTE)

    async def abreConsumoMesa(self, pedido: consumoPedido) -> listaDeMesa:
        mesa = self._mesas.buscar_aberta_por_numero(str(pedido.NUMERO_MESA))

        if mesa is None:
            raise Exception(f'a Mesa {pedido.NUMERO_MESA} ainda não foi aberta')

        consumidorFinal = self.checaConsumidorFinal()

        if not isinstance(consumidorFinal, clienteEndereco):
            raise Exception('Cliente consumidor final não cadastrado')

        dataHora = pedido.DATA_HORA

        ID_TRANSPORTE = await self.getTransporte()
        pedido.ID_CLIENTE = consumidorFinal.ID_CLIENTE
        pedido.ID_ENDERECO = consumidorFinal.ID_ENDERECO

        # NUMERO_VENDA é sequencial por ID_CAIXA, independente da ORIGEM do
        # pedido — calculado dentro da mesma transação do INSERT logo
        # abaixo (FOR UPDATE trava a leitura até o commit/rollback, então
        # duas gravações concorrentes no mesmo caixa não recebem o mesmo
        # número), em vez do valor fixo '0' que era gravado antes.
        campos = {
            'DATA_HORA': datetime.strptime(pedido.DATA_HORA, "%d/%m/%Y %H:%M"),
            'DATA_ENTREGA': datetime.strptime(pedido.DATA_HORA, "%d/%m/%Y %H:%M"),
            'DATA_HORA_AGENDA': datetime.strptime(pedido.DATA_HORA, "%d/%m/%Y %H:%M"),
            'TEMPO_ENTREGA': '',
            'TEMPO_RETIRADA_LOJA': datetime.strptime(pedido.DATA_HORA, "%d/%m/%Y %H:%M"),
            'TEMPO_MOTOBOY_CAMINHO': datetime.strptime(pedido.DATA_HORA, "%d/%m/%Y %H:%M"),
            'ID_CLIENTE': pedido.ID_CLIENTE,
            'ID_ENDERECO': pedido.ID_ENDERECO,
            'CPF': 'ISENTO',
            'IE': '',
            'NOME_CLIENTE': pedido.NOME_CLIENTE,
            'ENDERECO_CLIENTE': pedido.ENDERECO_CLIENTE,
            'BAIRRO_CLIENTE': pedido.BAIRRO_CLIENTE,
            'TELEFONE_CLIENTE': pedido.TELEFONE_CLIENTE,
            'LATITUDE': 0,
            'LONGITUDE': 0,
            'ORIGEM': pedido.ORIGEM,
            'ID_CAIXA': pedido.ID_CAIXA,
            # Sempre 3 (independe do que o cliente mandar): pedido de mesa
            # nasce direto como "salvo/ativo" — nunca em rascunho/pendente.
            'STATUS_PEDIDO': 3,
            'NUMERO_PESSOAS': 1,
            'NUMERO_VENDA': 0,  # sobrescrito abaixo, dentro da transação
            'TIPO_ADICIONAL': f'% geral',
            'TOTAL_PRODUTOS': 0,
            'TROCO': 0,
            'DESCONTO': 0,
            'ADICIONAL': pedido.PERCENTUAL_SERVICO,
            'TAXA_ENTREGA': 0,
            'TOTAL_PEDIDO': 0,
            'MOTIVO_DEVOLUCAO': '',
            'ID_TRANSPORTE': ID_TRANSPORTE,
            'INFO_ADICIONAL': '',
            'NUMERO_PEDIDO_ZE_DELIVERY': 0,
            'NUMERO_PEDIDO_DELIVERY': 0,
            'NUMERO_PEDIDO_LALAMOVE': '',
            'NUMERO_PEDIDO_IFOOD': '',
            'ID_PEDIDO_IFOOD': '',
            'TIPO_PEDIDO_IFOOD': 0,
            'CODIGO_IDENTIFICACAO_IFOOD': '',
            'ORDER_NUMBER_GOOMER': 0,
            'ID_PEDIDO_GOOMER': 0,
            'ORDER_NUMBER_WABIZ': 0,
            'INTERNAL_KEY_WABIZ': '',
            'ORDER_NUMBER_RAPPI': 0,
            'REQUEST_ID_FATTORINO': '',
            'INTERNAL_KEY_ZION': '',
            'MOTIVO_CANCELAMENTO': '',
            'COMENTARIOS_AVALIACAO': '',
            'NOTA_AVALIACAO': 0,
            'ORDEM_ROTEIRO': 0,
            'TEMPO_ATENDIMENTO_ROBO': datetime.strptime(pedido.DATA_HORA, "%d/%m/%Y %H:%M"),
            'TEMPO_ENTREGA_PEDIDO': datetime.strptime(pedido.DATA_HORA, "%d/%m/%Y %H:%M"),
            'ID_PEDIDO_LOCAL': 0,
            'ID_TERMINAL': 0,
        }

        with db.transaction() as conn:
            campos['NUMERO_VENDA'] = self._pedidos.proximo_numero_venda(pedido.ID_CAIXA, campos['ORIGEM'], conn=conn)

            numeroPedido = int(self._pedidos.inserir(campos, conn=conn))

            self._mesas.atualizar_pedido_por_numero_mesa(str(pedido.NUMERO_MESA), numeroPedido, conn=conn)

        retorno = listaDeMesa(
            NUMERO_PEDIDO=numeroPedido,
            MESA=pedido.NUMERO_MESA,
            DATA_HORA=dataHora,
            NOME_MESA=mesa.NOME_MESA,
            ORIGEM='Mesa',
            MESA_FECHADA=0,
            TOTAL_PEDIDO=0,
            TOTAL_PAGO=0,
            ID_CAIXA=pedido.ID_CAIXA,
            VALOR_ADICIONAL=0,
            PAGAMENTOS='',
            DESCONTO=0
        )

        return retorno

    async def imprimePreConta(self, filtro: preConta):
        self._atendimentoComanda.atualizar_impressao_preconta(
            filtro.NUMERO_PEDIDO, filtro.ADICIONAL, filtro.DESCONTO
        )

    async def imprimePreContaServico(self, filtro: preContaServico):
        pedido_atual = self._pedidos.buscar_por_numero(filtro.NUMERO_PEDIDO)

        if pedido_atual is None:
            raise Exception(f'Pedido {filtro.NUMERO_PEDIDO} não encontrado')

        total_produtos = self._get_total_produtos_por_itens(filtro.NUMERO_PEDIDO)
        taxa_entrega = 0 if pedido_atual.TAXA_ENTREGA is None else float(pedido_atual.TAXA_ENTREGA)
        desconto = 0 if pedido_atual.DESCONTO is None else float(pedido_atual.DESCONTO)
        adicional = 0 if filtro.TAXA_SERVICO is None else float(filtro.TAXA_SERVICO)

        total_pedido = round((total_produtos + adicional + taxa_entrega) - desconto, 2)

        self._pedidos.atualizar_totais_preconta(
            filtro.NUMERO_PEDIDO, total_produtos, adicional, filtro.NUMERO_PESSOAS, total_pedido
        )

        self._atendimentoComanda.atualizar_adicional_desconto(
            filtro.NUMERO_PEDIDO, adicional, desconto
        )

    def _idsAtendimentoParaCozinha(self, itens: itensSelecionados):
        # itens.IDs vêm de getItensImpressaoCozinha() como NUMERO_ITEM
        # (tb_item_pedido), mas quem controla impressão/mesa é
        # tb_atendimento_comanda (ID_ATENDIMENTO) — traduz um pro outro
        # casando por (NUMERO_PEDIDO, ID_PRODUTO), consumindo os
        # ID_ATENDIMENTO ainda não impressos em ordem (FIFO) pra lidar com
        # produtos repetidos no mesmo pedido.
        # Retorna (idsAtendimento, mesaAberta) — ([], None) se não casar nada.
        itensPedido = self._itensPedido.listar_produtos_por_numeros_item(itens.IDs)

        if not itensPedido:
            return [], None

        numeroPedido = itensPedido[0].NUMERO_PEDIDO

        candidatos = self._atendimentoComanda.listar_nao_impressos_por_comanda(numeroPedido)

        disponiveis_por_produto = defaultdict(list)
        for candidato in candidatos:
            disponiveis_por_produto[candidato.ID_PRODUTO].append(candidato.ID_ATENDIMENTO)

        idsAtendimento = []

        for item in itensPedido:
            fila = disponiveis_por_produto.get(item.ID_PRODUTO)
            if fila:
                idsAtendimento.append(fila.pop(0))

        if not idsAtendimento:
            return [], None

        return idsAtendimento, self._mesas.buscar_aberta_por_pedido(numeroPedido)

    async def enviaPedidoCozinha(self, itens: itensSelecionados):
        idsAtendimento, rec = self._idsAtendimentoParaCozinha(itens)

        if not idsAtendimento:
            return

        self._atendimentoComanda.atualizar_impressao_em_lote(
            idsAtendimento, itens.PRE_CONTA.ADICIONAL, itens.PRE_CONTA.DESCONTO,
            rec.NUMERO_MESA if rec is not None else '', rec.NOME_MESA if rec is not None else ''
        )

    async def registraEnvioCozinha(self, itens: itensSelecionados):
        """Para terminais que imprimem a comanda da cozinha localmente
        (appLite, impressora escolhida pelo nome): grava o mesmo que
        enviaPedidoCozinha — adicional, desconto, mesa — e deixa os itens
        no estado "já impresso" (QTDE_IMPRESSAO = 0), mas SEM ligar
        IMPRESSAO = 1, que faria o serviço de impressão do Zion PDV
        imprimir de novo."""
        idsAtendimento, rec = self._idsAtendimentoParaCozinha(itens)

        if not idsAtendimento:
            return

        self._atendimentoComanda.registrar_envio_cozinha_em_lote(
            idsAtendimento, itens.PRE_CONTA.ADICIONAL, itens.PRE_CONTA.DESCONTO,
            rec.NUMERO_MESA if rec is not None else '', rec.NOME_MESA if rec is not None else ''
        )

    async def registraPreConta(self, filtro: preConta):
        """Igual a imprimePreConta, sem ligar IMPRESSAO_PRECONTA = 1 — a
        pré-conta é impressa pelo próprio terminal (appLite)."""
        self._atendimentoComanda.atualizar_adicional_desconto(
            filtro.NUMERO_PEDIDO, filtro.ADICIONAL, filtro.DESCONTO
        )

    async def getItensImpressaoCozinha(self, filtro: filtroNumeroPedido) -> List[itensCozinha]:
        query = self._atendimentoComanda.buscar_itens_para_cozinha(filtro.NUMERO_PEDIDO)

        retorno = [
            itensCozinha(
                ID_ATENDIMENTO=item.ID_ATENDIMENTO,
                DESCRICAO_PRODUTO=item.DESCRICAO_PRODUTO
            )
            for item in query
        ]

        return sorted(retorno, key=lambda e: e.ID_ATENDIMENTO, reverse=True)

    async def listTributo(self) -> List[listaDeTributo]:
        query = self._tributos.listar_todos()

        lista = [
            listaDeTributo(
                ID_TRIBUTO=item.ID_TRIBUTO,
                NOME_OPERACAO=item.NOME_OPERACAO
            )
            for item in query
        ]

        retorno = sorted(lista, key=lambda e: e.NOME_OPERACAO)

        return retorno

    async def listItensParaNFe(self, filtro: filtroNumeroPedido) -> List[itemsNFe]:
        query = self._itensPedido.listar_por_pedido(filtro.NUMERO_PEDIDO)

        lista = [
            itemsNFe(
                NUMERO_ITEM=item.NUMERO_ITEM,
                DESCRICAO_PRODUTO=await self.getDescricaoProduto(item.ID_PRODUTO),
                QTDE=int(item.QTDE),
                PRECO=float(item.PRECO_UNITARIO),
                TOTAL=float(item.VALOR_TOTAL),
                ID_TRIBUTO=int(item.ID_TRIBUTO)
            )
            for item in query
        ]

        return lista

    async def setTributoItemPedido(self, item: itemTributo):
        self._itensPedido.atualizar_tributo(item.NUMERO_ITEM, item.ID_TRIBUTO)

    async def conferePagamento(self, record: listaDePagamentos):
        self._pagamentos.atualizar_valor_pago_stone(record.ID_PAGAMENTO, record.TOTAL_PAGO)
