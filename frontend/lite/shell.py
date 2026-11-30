"""Casca do Zion Mesas lite: cabeçalho, navegação salão <-> mesa,
teclado, preferências e o que é compartilhado entre as telas (caixa,
formas de pagamento, tributos, superTEF)."""

import asyncio
import threading

import flet as ft

from lite import theme, temaLocal
from lite.api import LiteAPI
from lite.caixa_screen import CaixaWidget
from lite.mesas_screen import MesasScreen
from lite.pedido_screen import PedidoScreen, TelaZeus, emite_nfce
from lite.prefs import carregaPrefs, gravaPrefs, carregaSuperTEF
from lite.widgets import icon_button, snack, loading_ring, dropdown
from lite import impressao


class MesaLite:
    def __init__(self, page: ft.Page):
        self.page = page
        self.api = LiteAPI()

        self.prefs = carregaPrefs()
        self.superTEF = carregaSuperTEF()

        # Impressora (pelo NOME) de tudo que a lite imprime: pré-conta,
        # cozinha, comanda do pedido, NFC-e e fechamento. Escolhida no
        # combo do salão e também nos combos da aba Pagamento e do
        # fechamento -- todos mostram/alteram esta mesma escolha.
        self.impressora = impressao.carrega_impressora()
        self._empresa = None

        self._formas = None
        self._tributos = None
        self.no_salao = True

        self.combo_impressora = self.novo_combo_impressora(width=250, label='Impressora')

        self.caixa = CaixaWidget(page, self.api, get_prefs=lambda: self.prefs,
                                 ao_mudar=lambda: self.salao.atualizar(mostraCarregando=False),
                                 app=self)
        self.salao = MesasScreen(page, self)
        self.pedido = PedidoScreen(page, self)

        # Status da NFC-e emitida ao fechar a mesa (o Zeus escreve aqui).
        self.nfce_ring = loading_ring(size=14)
        self.nfce_icone = ft.Icon(ft.icons.CHECK_CIRCLE, size=16, color=theme.OK, visible=False)
        self.nfce_texto = theme.body('', size=12, color=theme.INK_DIM, max_lines=1,
                                     overflow=ft.TextOverflow.ELLIPSIS, width=360)
        self.nfce_status = ft.Container(
            content=ft.Row(controls=[self.nfce_ring, self.nfce_icone, self.nfce_texto], spacing=6, tight=True),
            padding=ft.padding.symmetric(horizontal=10, vertical=6),
            bgcolor=theme.SURFACE_RAISED,
            border_radius=theme.RADIUS_PILL,
            visible=False,
            on_click=lambda e: self._esconde_nfce(),
            tooltip='Clique para esconder',
        )

        self.botao_tema = icon_button(
            ft.icons.LIGHT_MODE_OUTLINED if theme.MODO_ATUAL == 'escuro' else ft.icons.DARK_MODE_OUTLINED,
            'Tema claro' if theme.MODO_ATUAL == 'escuro' else 'Tema escuro',
            on_click=lambda e: self.alternarTema(),
        )

        self.header = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.icons.TABLE_RESTAURANT, color=theme.SIGNAL, size=20),
                    theme.display('Zion Mesas', size=18),
                    ft.Container(expand=True),
                    self.nfce_status,
                    self.combo_impressora,
                    self.caixa.botao,
                    self.caixa.botao_sangria,
                    self.caixa.botao_reforco,
                    self.caixa.botao_fechar,
                    icon_button(ft.icons.REFRESH, 'Atualizar (F5)', on_click=lambda e: self.atualizar()),
                    self.botao_tema,
                ],
                spacing=theme.SPACE_SM,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=theme.SURFACE,
            padding=ft.padding.symmetric(horizontal=theme.SPACE_LG, vertical=theme.SPACE_SM),
            border=ft.border.only(bottom=ft.BorderSide(1, theme.BORDER)),
        )

        self.body = ft.Container(content=self.salao.content, expand=True)

        self.content = ft.Column(controls=[self.header, self.body], spacing=0, expand=True)

    # -- ciclo de vida -------------------------------------------------

    def iniciar(self):
        self.page.on_keyboard_event = self._on_keyboard

        if not self.api.conexaoOk():
            snack(self.page, f'Servidor {self.api.api.url} não respondeu. Procurando o servidor na rede...', erro=True)
            threading.Thread(target=self._reconfigura, daemon=True).start()
            return

        self.caixa.verificar()
        self.salao.iniciar()
        self.salao.focar_busca()

    def _reconfigura(self):
        """Mesmo socorro de mesa.reconfigAPI: varre a rede atrás do
        backend e regrava cfg/prefServer.json."""
        try:
            from base.reconfig import Reconfig
            asyncio.run(Reconfig().reconfigIP())
        except Exception as ex:
            print(f'[MesaLite] reconfig: {ex}')

        self.api.recarregar()

        if not self.api.conexaoOk():
            snack(self.page, f'Servidor não encontrado ({self.api.api.url}). Verifique se o servidor da Zion está ligado.',
                  erro=True)

        self.caixa.verificar()
        self.salao.iniciar()

    def atualizar(self):
        self.caixa.verificar()

        if self.no_salao:
            self.salao.atualizar()
        else:
            self.pedido._carrega_aba(self.pedido.tabs.selected_index)

    def alternarTema(self):
        # Flet não recolore em massa: cada widget guarda a cor fixada ao
        # ser montado. Por isso reconstrói a interface inteira (mesmo self,
        # mesma page, não é restart). Nada se perde: itens e pagamentos já
        # estão no servidor, e adicional/desconto/cliente ainda não salvos
        # são salvos aqui, igual ao voltar() do pedido. Depois reabre a
        # mesma mesa na mesma aba.
        if self.nfce_ring.visible:
            # A thread da NFC-e escreve nos widgets do cabeçalho atual --
            # reconstruir agora deixaria o status órfão.
            snack(self.page, 'Aguarde terminar a emissão da NFC-e para trocar o tema', erro=True)
            return

        if self.pedido._ocupado:
            snack(self.page, 'Aguarde terminar o pagamento na maquininha para trocar o tema', erro=True)
            return

        mesa = None
        aba = 0

        if not self.no_salao and self.pedido.mesa is not None:
            if self.pedido._dirty:
                self.pedido._salva(silencioso=True)

            mesa = self.pedido.mesa
            aba = self.pedido.tabs.selected_index

        novo_modo = 'claro' if theme.MODO_ATUAL == 'escuro' else 'escuro'

        try:
            temaLocal.salvar(novo_modo)
        except Exception as ex:
            snack(self.page, f'Não foi possível gravar o tema escolhido: {ex}', erro=True)

        theme.aplicaTema(self.page, modo=novo_modo)

        # O salão antigo tem um loop de refresh em thread -- para antes que
        # o novo (de iniciar(), abaixo) comece, senão ficam dois rodando.
        self.salao.parar()

        self.__init__(self.page)

        self.page.controls = [self.content]
        self.page.update()
        self.iniciar()

        if mesa is not None:
            self.abre_pedido(mesa, aba)

    # -- navegação -----------------------------------------------------

    def mostra(self, control: ft.Control):
        self.no_salao = control is self.salao.content
        self.body.content = control
        self.body.update()

    def mostra_salao(self):
        self.mostra(self.salao.content)
        self.salao.atualizar(mostraCarregando=False)
        self.salao.focar_busca()

    def abre_pedido(self, mesa, aba: int = 0):
        self.no_salao = False
        self.pedido.abrir(mesa, aba)

    def dialogo_aberto(self) -> bool:
        try:
            return any(
                isinstance(c, (ft.AlertDialog, ft.DatePicker, ft.BottomSheet)) and getattr(c, 'open', False)
                for c in self.page.overlay
            )
        except Exception:
            return False

    def _on_keyboard(self, e: ft.KeyboardEvent):
        if self.dialogo_aberto():
            return

        if e.key == 'F5':
            self.atualizar()
            return

        if not self.no_salao:
            self.pedido.on_keyboard(e)

    # -- compartilhado ---------------------------------------------------

    def grava_prefs(self):
        try:
            gravaPrefs(self.prefs)
        except Exception as ex:
            snack(self.page, f'Não foi possível gravar as preferências: {ex}', erro=True)

    def formas_pagto(self):
        if not self._formas:
            try:
                self._formas = self.api.listaFormaPagto()
            except Exception as ex:
                snack(self.page, f'Não foi possível carregar as formas de pagamento: {ex}', erro=True)
                return []

        return self._formas

    def tributos(self):
        if not self._tributos:
            self._tributos = self.api.listTributo()

        return self._tributos

    # -- impressora -------------------------------------------------------

    def novo_combo_impressora(self, width=250, label='Impressora') -> ft.Dropdown:
        """Combo com os NOMES das impressoras do Windows, ligado à escolha
        única do terminal (self.impressora)."""
        nomes = impressao.listar_impressoras()

        if self.impressora and self.impressora not in nomes:
            nomes.append(self.impressora)

        combo = dropdown(label, [ft.dropdown.Option(n) for n in nomes], value=self.impressora or None,
                         width=width, dense=True)
        combo.on_change = lambda e, c=combo: self.define_impressora(c.value)
        combo.tooltip = 'Pré-conta, cozinha, pedido, NFC-e e fechamento saem nesta impressora'

        return combo

    def define_impressora(self, nome: str):
        nome = nome or ''

        if nome == self.impressora:
            return

        self.impressora = nome

        try:
            impressao.grava_impressora(nome)
        except Exception as ex:
            snack(self.page, f'Não foi possível gravar a impressora escolhida: {ex}', erro=True)

        # Mantém o combo do salão igual quando a troca vem de outro combo.
        if self.combo_impressora.value != nome:
            self.combo_impressora.value = nome
            try:
                self.combo_impressora.update()
            except Exception:
                pass

        snack(self.page, f'Impressões em: {nome}')

    def empresa(self) -> str:
        if self._empresa is None:
            self._empresa = self.api.nomeEmpresa()

        return self._empresa

    def _imprime(self, linhas, titulo) -> bool:
        try:
            impressao.imprime_linhas(self.impressora, linhas, titulo)
            return True
        except Exception as ex:
            msg = str(ex.args[0]) if ex.args else str(ex)
            snack(self.page, f'{titulo}: não foi possível imprimir em "{self.impressora}" ({msg})', erro=True)
            return False

    def imprime_pre_conta(self, mesa: int, nome_mesa: str, numero_pedido: int, adicional: float, desconto: float) -> bool:
        """Mesmo efeito de imprimePreConta no banco (registraPreConta) +
        impressão local na impressora escolhida."""
        if not self.impressora:
            snack(self.page, 'Escolha a impressora no topo da tela', erro=True)
            return False

        try:
            self.api.registraPreConta(numero_pedido, adicional, desconto)
            pedido = self.api.getPedido(numero_pedido)
        except Exception as ex:
            snack(self.page, f'Não foi possível preparar a pré-conta: {ex}', erro=True)
            return False

        return self._imprime(
            impressao.linhas_pre_conta(self.empresa(), mesa, nome_mesa, numero_pedido, pedido.ITEMS, adicional, desconto),
            'Pré-conta',
        )

    def imprime_cozinha(self, mesa: int, nome_mesa: str, numero_pedido: int, itens) -> bool:
        return self._imprime(impressao.linhas_cozinha(mesa, nome_mesa, numero_pedido, itens), 'Cozinha')

    def imprime_comanda(self, mesa: int, nome_mesa: str, numero_pedido: int, itens, total, pagamentos) -> bool:
        return self._imprime(
            impressao.linhas_comanda(self.empresa(), mesa, nome_mesa, numero_pedido, itens, total, pagamentos),
            'Pedido',
        )

    # -- NFC-e ao fechar a mesa ------------------------------------------

    def emite_nfce_em_segundo_plano(self, numero_pedido: int, mesa: int):
        """historicoPedido.concluiPagamentos fecha o diálogo e emite a
        NFC-e em seguida; aqui a emissão roda numa thread e o andamento
        aparece no cabeçalho, sem prender o operador no salão."""
        self.nfce_ring.visible = True
        self.nfce_icone.visible = False
        self.nfce_texto.value = f'Mesa {mesa}: aguarde a emissão da NFC-e...'
        self.nfce_texto.color = theme.INK_DIM
        self.nfce_status.visible = True
        self.nfce_status.update()

        def _rodar():
            tela = TelaZeus(self.page, self.prefs, self.nfce_texto, self.nfce_icone)

            try:
                emite_nfce(tela, numero_pedido, self.impressora)
            except Exception as ex:
                msg = str(ex.args[0]) if ex.args else str(ex)
                self.nfce_texto.value = f'Mesa {mesa}: {msg}'
                tela.resumeIconNFCe(False)
                snack(self.page, f'NFC-e da mesa {mesa}: {msg}', erro=True)
            finally:
                self.nfce_ring.visible = False

                prefixo = f'Mesa {mesa}: '

                if not (self.nfce_texto.value or '').startswith(prefixo):
                    self.nfce_texto.value = prefixo + (self.nfce_texto.value or '')

                if tela.autorizada:
                    self.nfce_texto.color = theme.OK
                elif tela.autorizada is False:
                    self.nfce_texto.color = theme.DANGER

                self.nfce_texto.tooltip = self.nfce_texto.value

                try:
                    self.nfce_status.update()
                except Exception:
                    pass

        threading.Thread(target=_rodar, daemon=True).start()

    def _esconde_nfce(self):
        if self.nfce_ring.visible:
            return

        self.nfce_status.visible = False
        self.nfce_status.update()
