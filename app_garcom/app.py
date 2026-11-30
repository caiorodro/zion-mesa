from __future__ import annotations

import asyncio
import json
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import flet as ft

from models.domain import OrderItem, Product, ProductOptional, SelectedOptional
from models.fechamentoMesa import fechamentoMesa
from models.pagamentoPedido import pagamentoPedido
from models.pedidoPagamento import pedidoPagamento
from models.prefServer import prefServer
from services.api_client import BackendClient
from services.cache_service import CacheService
from services.history_service import HistoryService
from superTEF.models.paymentResponse import pedidoPagamento_SuperTEF, payment_Response
from superTEF.models.superTEF_Client import superTEF_Client
from superTEF.views.payment import payment_SuperTEF


class GarcomApp:
    _PAGE_SIZE = 20
    _HEADER_HEIGHT = 170
    _FOOTER_HEIGHT = 162
    _BODY_VERTICAL_PADDING = 24
    _MAIN_ROUTE = "/atendimento"
    _PRE_CONTA_SNAPSHOT_LIMIT = 40

    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "Atendimento de Mesa"
        self.page.window_min_width = 390
        self.page.window_min_height = 700
        self.page.padding = 0
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.scroll = ft.ScrollMode.HIDDEN
        self.page.bgcolor = "#F4EFE4"

        self.base_dir = Path(__file__).parent
        self.cache = CacheService(self.base_dir / "data" / "produtos_cache.json")
        self.history = HistoryService(self.base_dir / "data" / "ultimos_itens.json")
        self.api = BackendClient(base_url=self._resolve_backend_base_url())

        self.products: List[Product] = []
        self.optionals_by_product: Dict[int, List[ProductOptional]] = {}
        self.filtered_products: List[Product] = []
        self.order_items: Dict[int, OrderItem] = {}
        self.pre_conta_items_by_order: Dict[int, List[Dict[str, object]]] = {}

        self.table_number: Optional[int] = None
        self.table_name: str = ""
        self.current_order_number: int = 0
        self.current_table_total_backend: Optional[float] = None
        self.opened_order_qty_by_product: Dict[int, int] = {}

        # Estado da paginacao
        self._page_index: int = 0

        self.search_field = ft.TextField(
            hint_text="Pesquisar: ex. dup mal 35",
            border_radius=14,
            prefix_icon=ft.icons.SEARCH,
            text_size=14,
            on_change=self._on_search_change,
            expand=True,
            height=48,
            dense=False,
            content_padding=ft.padding.symmetric(horizontal=12, vertical=12),
        )
        self.search_field_host = ft.Container(
            content=self.search_field,
            height=50,
            expand=True,
            padding=0,
        )

        self.recent_buttons_row = ft.Row(scroll=ft.ScrollMode.AUTO, spacing=8)
        self.products_column = ft.ListView(spacing=10, expand=True, padding=0)
        self.pagination_row = ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=8)
        self.products_host = ft.Container(content=self.products_column, expand=True)

        self.table_label = ft.Text("Mesa não informada", size=14, color="#5C4D3A")
        self.total_label = ft.Text(
            "Total: R$ 0,00", size=19, weight=ft.FontWeight.BOLD, color="#2A251F"
        )
        self.system_label = ft.Text("", size=11, color="#6B635A")
        self.btn_pre_conta = ft.OutlinedButton(
            "Pré-conta",
            icon=ft.icons.PRINT_OUTLINED,
            on_click=self._open_pre_conta_dialog,
            disabled=True,
            style=ft.ButtonStyle(color="#5C4D3A"),
        )

        self.page.on_route_change = self._on_route_change
        self.page.on_view_pop = self._on_view_pop

        self._build_layout()
        self.page.go(self._MAIN_ROUTE)
        self.page.on_resize = self._on_page_resize
        self._load_initial_data()
        self._apply_dynamic_list_height()

    def _get_open_dialogs(self) -> List[ft.AlertDialog]:
        dialogs: List[ft.AlertDialog] = []
        for control in getattr(self.page, "overlay", []) or []:
            if isinstance(control, ft.AlertDialog) and bool(getattr(control, "open", False)):
                dialogs.append(control)
        return dialogs

    def _close_top_dialog(self) -> bool:
        dialogs = self._get_open_dialogs()
        if not dialogs:
            return False
        self.page.close(dialogs[-1])
        return True

    def _on_route_change(self, _=None) -> None:
        if self.page.route == self._MAIN_ROUTE:
            return

        self._close_top_dialog()
        self.page.go(self._MAIN_ROUTE)

    def _on_view_pop(self, _=None) -> None:
        if self._close_top_dialog():
            return
        self.page.go(self._MAIN_ROUTE)

    def _build_layout(self) -> None:
        header = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text("Atendimento", size=18, weight=ft.FontWeight.W_700, color="#2A251F"),
                            ft.Row(
                                controls=[
                                    ft.FilledButton(
                                        "Pagto",
                                        icon=ft.icons.PAYMENTS_OUTLINED,
                                        on_click=self._on_payment_click,
                                        style=ft.ButtonStyle(bgcolor="#2F7C4A", color="#FFFFFF")
                                    ),
                                    ft.FilledButton(
                                        "Cardápio",
                                        icon=ft.icons.SYNC,
                                        on_click=self._on_refresh_cache,
                                        style=ft.ButtonStyle(bgcolor="#8A5A44", color="#FFFFFF"),
                                    )
                                ],
                                spacing=8
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        spacing=8,
                    ),
                    ft.Column(
                        controls=[self.search_field_host, self.recent_buttons_row],
                        spacing=0,
                    ),
                ],
                spacing=8,
            ),
            height=self._HEADER_HEIGHT,
            padding=18,
            border_radius=ft.border_radius.only(bottom_left=26, bottom_right=26),
            bgcolor="#E8DCC8",
            gradient=ft.LinearGradient(
                begin=ft.alignment.top_left,
                end=ft.alignment.bottom_right,
                colors=["#F3E5CE", "#DFC7A7"],
            ),
        )

        footer = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            self.table_label,
                            ft.TextButton("Definir mesa", on_click=self._open_table_dialog),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        controls=[
                            self.total_label,
                            ft.Row(
                                controls=[
                                    self.btn_pre_conta,
                                    ft.FilledButton(
                                        "Conferir",
                                        icon=ft.icons.RECEIPT_LONG,
                                        on_click=self._open_review_dialog,
                                        style=ft.ButtonStyle(bgcolor="#2A251F", color="#F7F3EB"),
                                    ),
                                ],
                                spacing=8,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    self.pagination_row,
                    self.system_label,
                ],
                spacing=0,
            ),
            height=self._FOOTER_HEIGHT,
            padding=ft.padding.symmetric(horizontal=12, vertical=4),
            bgcolor="#EDE4D6",
        )

        body = ft.Container(
            content=ft.Column(
                controls=[
                    self.products_host,
                ],
                spacing=8,
                expand=True,
            ),
            padding=ft.padding.symmetric(horizontal=14, vertical=12),
            expand=True,
        )

        self.page.add(ft.Column([header, body, footer], expand=True, spacing=0))

    def _on_page_resize(self, _=None) -> None:
        self._apply_dynamic_list_height()

    def _apply_dynamic_list_height(self) -> None:
        window_h = None
        try:
            window_h = self.page.window.height
        except Exception:
            window_h = None

        if not window_h:
            window_h = self.page.height or 0

        if not window_h:
            return

        list_height = max(
            220,
            int(window_h) - self._HEADER_HEIGHT - self._FOOTER_HEIGHT - self._BODY_VERTICAL_PADDING,
        )
        self.products_host.height = list_height
        try:
            self.products_host.update()
        except Exception:
            pass

    def _load_initial_data(self) -> None:
        self._load_cache_only()
        self._refresh_recent_buttons()
        self._update_system_info()

        try:
            products_raw, optionals_raw = self.api.get_products_and_optionals()
            normalized_products = self._normalize_products(products_raw)
            normalized_optionals = self._normalize_optionals(optionals_raw)
            if normalized_products:
                self.cache.save(normalized_products, normalized_optionals)
                self._load_cache_only()
                self._notify("Cache atualizado do backend", success=True)
        except Exception:
            if not self.products:
                self._notify("Não foi possível carregar produtos do backend e o cache local está vazio")

    def _load_cache_only(self) -> None:
        data = self.cache.load()
        self.products = []
        for item in data.get("products", []):
            if not isinstance(item, dict):
                continue
            try:
                product = Product(
                    id_produto=int(item.get("id_produto", 0) or 0),
                    descricao=str(item.get("descricao") or "").strip(),
                    descricao_abreviada=str(item.get("descricao_abreviada") or "").strip(),
                    preco=float(item.get("preco", 0) or 0),
                    foto_url=str(item.get("foto_url") or "").strip(),
                    id_tributo=int(item.get("id_tributo", 0) or 0),
                    codigo_produto=str(item.get("codigo_produto") or ""),
                )
            except Exception:
                continue

            if product.id_produto <= 0 or not product.descricao:
                continue
            if not product.descricao_abreviada:
                product.descricao_abreviada = product.descricao[:55]
            self.products.append(product)

        optionals: List[ProductOptional] = []
        for item in data.get("optionals", []):
            if not isinstance(item, dict):
                continue
            try:
                optionals.append(
                    ProductOptional(
                        id_opcional=int(item.get("id_opcional", 0) or 0),
                        id_produto=int(item.get("id_produto", 0) or 0),
                        descricao=str(item.get("descricao") or "").strip(),
                        valor_opcional=float(item.get("valor_opcional", 0) or 0),
                    )
                )
            except Exception:
                continue
        self.optionals_by_product = {}
        for op in optionals:
            self.optionals_by_product.setdefault(op.id_produto, []).append(op)

        self.filtered_products = list(self.products)
        self._page_index = 0
        self._render_products()

    def _normalize_products(self, rows: List[Dict]) -> List[Dict]:
        normalized: List[Dict] = []
        for row in rows:
            descricao = str(row.get("DESCRICAO_PRODUTO") or row.get("DESCRICAO") or "").strip()
            if not descricao:
                continue

            preco = row.get("PRECO")
            if preco is None:
                preco = row.get("PRECO_BALCAO", 0)

            # Aceita FOTO_PRODUTO (tb_cardapio_digital), FOTO_BASE64, FOTO e FOTO_URL
            foto_raw = (
                row.get("FOTO_PRODUTO")
                or row.get("foto_produto")
                or row.get("FOTO_BASE64")
                or row.get("FOTO")
                or row.get("FOTO_URL")
                or ""
            )
            foto = str(foto_raw).strip()
            if foto.lower() == "none":
                foto = ""

            normalized.append(
                {
                    "id_produto": int(row.get("ID_PRODUTO", 0)),
                    "descricao": descricao,
                    "descricao_abreviada": descricao[:55],
                    "preco": float(preco or 0),
                    "foto_url": foto,
                    "id_tributo": int(row.get("ID_TRIBUTO", 0) or 0),
                    "codigo_produto": str(row.get("CODIGO_PRODUTO") or ""),
                }
            )
        return normalized

    def _normalize_optionals(self, rows: List[Dict]) -> List[Dict]:
        normalized: List[Dict] = []

        def _to_float(value) -> float:
            if isinstance(value, str):
                value = value.strip().replace(".", "").replace(",", ".")
            return float(value or 0)

        for row in rows:
            id_produto_raw = (
                row.get("ID_PRODUTO")
                or row.get("id_produto")
                or row.get("produto_id")
                or row.get("IDPRODUTO")
                or 0
            )
            try:
                id_produto = int(id_produto_raw or 0)
            except Exception:
                continue

            if id_produto <= 0:
                continue

            id_opcional_raw = (
                row.get("ID_OPCIONAL")
                or row.get("id_opcional")
                or row.get("opcional_id")
                or row.get("IDOPCIONAL")
                or 0
            )

            descricao = str(
                row.get("DESCRICAO_OPCIONAL")
                or row.get("descricao_opcional")
                or row.get("DESCRICAO")
                or row.get("descricao")
                or ""
            ).strip()

            valor_raw = (
                row.get("VALOR_OPCIONAL")
                or row.get("valor_opcional")
                or row.get("PRECO_OPCIONAL")
                or row.get("preco_opcional")
                or row.get("VALOR")
                or row.get("valor")
                or 0
            )

            normalized.append(
                {
                    "id_opcional": int(id_opcional_raw or 0),
                    "id_produto": id_produto,
                    "descricao": descricao,
                    "valor_opcional": _to_float(valor_raw),
                }
            )
        return normalized

    def _tokenize(self, text: str) -> List[str]:
        tokens = []
        for chunk in text.lower().split(" "):
            token = self._normalize_text(chunk.strip())
            if token:
                tokens.append(token)
        return tokens

    def _normalize_text(self, text: str) -> str:
        normalized = unicodedata.normalize("NFKD", text)
        without_marks = "".join(ch for ch in normalized if not unicodedata.combining(ch))
        return without_marks.lower()

    def _matches(self, product: Product, tokens: List[str]) -> bool:
        haystack = self._normalize_text(product.descricao)
        return all(token in haystack for token in tokens)

    def _on_search_change(self, _) -> None:
        tokens = self._tokenize(self.search_field.value or "")
        if not tokens:
            self.filtered_products = list(self.products)
        else:
            self.filtered_products = [p for p in self.products if self._matches(p, tokens)]
        self._page_index = 0
        self._render_products()

    # ─────────────────── Image helper ──────────────────────────────────────────────

    def _image_placeholder(self, size: int = 70) -> ft.Container:
        return ft.Container(
            width=size,
            height=size,
            bgcolor="#DDC9B0",
            border_radius=8,
            alignment=ft.alignment.center,
            content=ft.Icon(ft.icons.RESTAURANT_MENU, color="#6B635A"),
        )

    def _build_image(self, foto_url: str, size: int = 70) -> ft.Control:
        """Suporta URL convencional, data-URI base64 e string base64 pura."""
        placeholder = self._image_placeholder(size)
        foto = (foto_url or "").strip()

        if not foto:
            return placeholder

        # data URI: data:image/jpeg;base64,/9j/...
        if foto.startswith("data:image"):
            try:
                b64_data = foto.split(",", 1)[1].strip()
            except IndexError:
                b64_data = ""
            if not b64_data:
                return placeholder
            return ft.Image(
                src_base64=b64_data,
                width=size, height=size,
                fit=ft.ImageFit.COVER,
                border_radius=8,
                error_content=placeholder,
            )

        # String base64 pura (sem prefixo http e comprimento tipico de base64)
        if not foto.startswith("http") and len(foto) > 60:
            return ft.Image(
                src_base64=foto,
                width=size, height=size,
                fit=ft.ImageFit.COVER,
                border_radius=8,
                error_content=placeholder,
            )

        # URL convencional
        if not foto:
            return placeholder
        return ft.Image(
            src=foto,
            width=size, height=size,
            fit=ft.ImageFit.COVER,
            border_radius=8,
            error_content=placeholder,
        )

    # ─────────────────── Product card ──────────────────────────────────────────────

    def _make_product_card(self, product: Product) -> ft.Container:
        order_item = self.order_items.get(
            product.id_produto, OrderItem(product=product, qtde=0)
        )
        qty = order_item.qtde
        pid = product.id_produto

        # Funcoes nomeadas com closure explicita sobre pid — evita late-binding em loops
        def on_minus(e, _pid=pid):
            self._change_qty_by_id(_pid, -1)

        def on_plus(e, _pid=pid):
            self._change_qty_by_id(_pid, +1)

        def on_optionals(e, _p=product):
            self._open_optionals_dialog(_p)

        return ft.Container(
            content=ft.Row(
                controls=[
                    self._build_image(product.foto_url),
                    ft.Column(
                        controls=[
                            ft.Text(
                                product.descricao_abreviada,
                                size=15,
                                weight=ft.FontWeight.W_600,
                                color="#2A251F",
                                max_lines=2,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Text(f"R$ {self._fmt_currency(product.preco)}", size=14),
                            ft.Row(
                                controls=[
                                    ft.IconButton(
                                        icon=ft.icons.REMOVE_CIRCLE_OUTLINE,
                                        icon_color="#8A5A44",
                                        icon_size=22,
                                        on_click=on_minus,
                                    ),
                                    ft.Container(
                                        content=ft.Text(
                                            str(qty),
                                            size=16,
                                            text_align=ft.TextAlign.CENTER,
                                            weight=ft.FontWeight.BOLD,
                                        ),
                                        width=32,
                                        alignment=ft.alignment.center,
                                    ),
                                    ft.IconButton(
                                        icon=ft.icons.ADD_CIRCLE,
                                        icon_color="#8A5A44",
                                        icon_size=22,
                                        on_click=on_plus,
                                    ),
                                    ft.TextButton(
                                        "Opcionais / Obs",
                                        on_click=on_optionals,
                                    ),
                                ],
                                spacing=0,
                            ),
                        ],
                        spacing=4,
                        expand=True,
                    ),
                ],
                alignment=ft.MainAxisAlignment.START,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=10,
            border_radius=14,
            bgcolor="#FFF9F0",
            border=ft.border.all(1, "#E4D4BF"),
        )

    # ─────────────────── Render + paginacao ────────────────────────────────────────

    def _render_products(self) -> None:
        total = len(self.filtered_products)
        max_pages = max(1, (total + self._PAGE_SIZE - 1) // self._PAGE_SIZE)
        self._page_index = max(0, min(self._page_index, max_pages - 1))

        start = self._page_index * self._PAGE_SIZE
        end = start + self._PAGE_SIZE
        page_items = self.filtered_products[start:end]

        self.products_column.controls = [
            self._make_product_card(p) for p in page_items
        ]

        # Paginador
        self.pagination_row.controls.clear()
        if max_pages > 1:
            prev_disabled = self._page_index == 0
            next_disabled = self._page_index >= max_pages - 1

            def on_prev(e):
                self._page_index -= 1
                self._render_products()

            def on_next(e):
                self._page_index += 1
                self._render_products()

            self.pagination_row.controls = [
                ft.IconButton(
                    icon=ft.icons.CHEVRON_LEFT,
                    on_click=on_prev,
                    disabled=prev_disabled,
                ),
                ft.Text(
                    f"{self._page_index + 1} / {max_pages}  ({total} produtos)",
                    size=13,
                    color="#2A251F",
                ),
                ft.IconButton(
                    icon=ft.icons.CHEVRON_RIGHT,
                    on_click=on_next,
                    disabled=next_disabled,
                ),
            ]

        self._refresh_total()
        self.products_column.update()
        self.pagination_row.update()
        self.total_label.update()

    def _change_qty_by_id(self, product_id: int, delta: int) -> None:
        product = next((p for p in self.products if p.id_produto == product_id), None)
        if product is None:
            return
        self._change_qty(product, delta)

    def _change_qty(self, product: Product, delta: int) -> None:
        if delta > 0 and not self.table_number:
            # Abre dialogo e, apos confirmar mesa, executa a inclusao do item automaticamente
            self._open_table_dialog(
                after_confirm=lambda: self._change_qty(product, delta)
            )
            return

        item = self.order_items.get(product.id_produto)
        if item is None:
            item = OrderItem(product=product, qtde=0)
            self.order_items[product.id_produto] = item

        # Local edit takes precedence over backend snapshot total.
        self.current_table_total_backend = None

        next_qty = max(0, item.qtde + delta)
        item.qtde = next_qty

        if next_qty == 0:
            self.order_items.pop(product.id_produto, None)

        self._render_products()

    def _open_optionals_dialog(self, product: Product) -> None:
        if not self.table_number:
            self._open_table_dialog(after_confirm=lambda: self._open_optionals_dialog(product))
            return

        order_item = self.order_items.get(product.id_produto, OrderItem(product=product, qtde=0))

        optionals = self.optionals_by_product.get(product.id_produto, [])

        saved_qtde_by_optional: Dict[int, int] = {
            sel.id_opcional: int(sel.qtde or 0) for sel in order_item.selected_optionals
        }
        default_qty = max(1, int(order_item.qtde or 1))
        optional_spins: List[tuple[ProductOptional, ft.TextField]] = []

        for op in optionals:
            spin = ft.TextField(
                value=str(saved_qtde_by_optional.get(op.id_opcional, default_qty)),
                text_align=ft.TextAlign.CENTER,
                width=56,
                keyboard_type=ft.KeyboardType.NUMBER,
                border_radius=8,
                dense=True,
            )

            def _sanitize_spin(e, _spin=spin):
                v = (_spin.value or "").strip()
                if not v.isdigit() or int(v) < 0:
                    _spin.value = "0"
                    _spin.update()

            def _dec_spin(_, _spin=spin):
                v = int(_spin.value or "0")
                _spin.value = str(max(0, v - 1))
                _spin.update()

            def _inc_spin(_, _spin=spin):
                v = int(_spin.value or "0")
                _spin.value = str(v + 1)
                _spin.update()

            spin.on_change = _sanitize_spin

            optional_spins.append((op, spin))

        obs_input = ft.TextField(
            label="Observação do item",
            value=order_item.observacao,
            multiline=True,
            min_lines=2,
            max_lines=4,
        )

        content_controls: List[ft.Control] = [
            ft.Row(
                controls=[
                    self._build_image(product.foto_url),
                    ft.Column(
                        controls=[
                            ft.Text(product.descricao, weight=ft.FontWeight.BOLD),
                            ft.Text(
                                f"R$ {product.preco:,.2f}".replace(",", "_").replace(".", ",").replace("_", "."),
                                size=12,
                                color="#5C4D3A",
                            ),
                        ],
                        spacing=4,
                        tight=True,
                        expand=True,
                    ),
                ],
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Text("Defina a quantidade de cada opcional e registre observações", size=12),
        ]

        if optional_spins:
            optional_rows: List[ft.Control] = []
            for op, spin in optional_spins:
                def _dec_opt(e, _s=spin):
                    v = int(_s.value or "0")
                    _s.value = str(max(0, v - 1))
                    _s.update()

                def _inc_opt(e, _s=spin):
                    v = int(_s.value or "0")
                    _s.value = str(v + 1)
                    _s.update()

                optional_rows.append(
                    ft.Row(
                        controls=[
                            ft.Text(
                                f"{op.descricao} (+R$ {op.valor_opcional:,.2f})".replace(",", "_").replace(".", ",").replace("_", "."),
                                expand=True,
                                size=13,
                            ),
                            ft.IconButton(icon=ft.icons.REMOVE_CIRCLE_OUTLINE, icon_size=20, on_click=_dec_opt),
                            spin,
                            ft.IconButton(icon=ft.icons.ADD_CIRCLE, icon_size=20, on_click=_inc_opt),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    )
                )
            content_controls.append(ft.Column(optional_rows, scroll=ft.ScrollMode.AUTO, height=220))
        else:
            content_controls.append(ft.Text("Este item não possui opcionais cadastrados.", size=12))

        content_controls.append(obs_input)

        def on_save(e):
            selected: List[SelectedOptional] = []
            for op, spin in optional_spins:
                raw = (spin.value or "0").strip()
                qty = int(raw) if raw.isdigit() else 0
                if qty > 0:
                    selected.append(SelectedOptional(optional=op, qtde=qty))

            order_item.selected_optionals = selected
            order_item.observacao = obs_input.value.strip()
            if order_item.qtde == 0:
                order_item.qtde = 1
            self.order_items[product.id_produto] = order_item
            # Local edit takes precedence over backend snapshot total.
            self.current_table_total_backend = None
            self.page.close(dialog)
            self._render_products()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Opcionais e observação"),
            content=ft.Column(content_controls, tight=True, width=460),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.page.close(dialog)),
                ft.FilledButton("Salvar", on_click=on_save),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.open(dialog)

    def _open_table_dialog(self, _=None, after_confirm=None) -> None:
        mesa_spin_field = ft.TextField(
            value="1",
            text_align=ft.TextAlign.CENTER,
            width=80,
            keyboard_type=ft.KeyboardType.NUMBER,
            border_radius=8,
        )

        def _sanitize_spin(e):
            v = (mesa_spin_field.value or "").strip()
            if not v.isdigit() or int(v) < 1:
                mesa_spin_field.value = "1"
                mesa_spin_field.update()

        def _dec_mesa(_):
            v = int(mesa_spin_field.value or "1")
            if v > 1:
                mesa_spin_field.value = str(v - 1)
                mesa_spin_field.update()

        def _inc_mesa(_):
            v = int(mesa_spin_field.value or "1")
            mesa_spin_field.value = str(v + 1)
            mesa_spin_field.update()

        mesa_spin_field.on_change = _sanitize_spin

        mesa_spin_row = ft.Row(
            [
                ft.IconButton(icon=ft.icons.REMOVE_CIRCLE_OUTLINE, on_click=_dec_mesa, icon_size=28),
                mesa_spin_field,
                ft.IconButton(icon=ft.icons.ADD_CIRCLE, on_click=_inc_mesa, icon_size=28),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        nome_input = ft.TextField(hint_text="(opcional)", expand=True)

        def on_confirm(e):
            value = (mesa_spin_field.value or "").strip()
            if not value.isdigit() or int(value) < 1:
                self._notify("Informe um número de mesa válido")
                return
            mesa = int(value)
            tem_consumo = False
            numero_pedido = 0
            total_produtos_backend: Optional[float] = None
            try:
                tem_consumo, numero_pedido, total_produtos_backend = self.api.consulta_consumo_mesa(mesa)
            except Exception:
                tem_consumo = False
                numero_pedido = 0
                total_produtos_backend = None

            self.table_number = int(value)
            self.table_name = (nome_input.value or "").strip()
            self.table_label.value = (
                f"Mesa: {self.table_number} | Nome: {self.table_name or '-'}"
            )
            self.order_items.clear()
            self.opened_order_qty_by_product = {}
            self.current_order_number = int(numero_pedido or 0)
            self.current_table_total_backend = (
                float(total_produtos_backend)
                if total_produtos_backend is not None and float(total_produtos_backend) >= 0
                else None
            )

            if tem_consumo and self.current_order_number > 0:
                try:
                    total_do_pedido = self.api.get_total_itens_pedido(self.current_order_number)
                    if total_do_pedido is not None and total_do_pedido >= 0:
                        self.current_table_total_backend = float(total_do_pedido)
                except Exception:
                    pass

                try:
                    rows_raw = self.api.get_order_items(self.current_order_number)
                except Exception:
                    rows_raw = []

                for item in rows_raw:
                    id_produto = int(
                        item.get("ID_PRODUTO", 0)
                        or item.get("id_produto", 0)
                        or item.get("produto_id", 0)
                        or 0
                    )
                    descricao = str(
                        item.get("PRODUTO")
                        or item.get("produto")
                        or item.get("DESCRICAO_PRODUTO")
                        or item.get("DESCRICAO")
                        or item.get("descricao")
                        or "Item"
                    ).strip()
                    qtde = max(1, int(item.get("QTDE", 0) or item.get("qtde", 0) or 0))
                    preco_unitario = float(
                        item.get("PRECO_UNITARIO", 0)
                        or item.get("preco_unitario", 0)
                        or item.get("VALOR_UNITARIO", 0)
                        or item.get("valor_unitario", 0)
                        or 0
                    )
                    valor_total = float(item.get("VALOR_TOTAL", 0) or item.get("valor_total", 0) or 0)
                    if valor_total <= 0 and qtde > 0:
                        valor_total = round(qtde * preco_unitario, 2)
                    if preco_unitario <= 0 and qtde > 0 and valor_total > 0:
                        preco_unitario = round(valor_total / qtde, 2)

                    product = next((p for p in self.products if p.id_produto == id_produto), None)
                    if product is None:
                        product = Product(
                            id_produto=id_produto,
                            descricao=descricao,
                            descricao_abreviada=descricao[:55],
                            preco=preco_unitario,
                            foto_url=str(item.get("FOTO_PRODUTO") or item.get("foto_produto") or ""),
                            id_tributo=0,
                            codigo_produto=str(item.get("CODIGO_PRODUTO") or item.get("codigo_produto") or ""),
                        )
                    else:
                        product = Product(
                            id_produto=product.id_produto,
                            descricao=product.descricao,
                            descricao_abreviada=product.descricao_abreviada,
                            preco=preco_unitario if preco_unitario > 0 else product.preco,
                            foto_url=product.foto_url,
                            id_tributo=product.id_tributo,
                            codigo_produto=product.codigo_produto,
                        )

                    self.order_items[product.id_produto] = OrderItem(product=product, qtde=qtde)

                self.opened_order_qty_by_product = {
                    pid: int(item.qtde or 0)
                    for pid, item in self.order_items.items()
                    if int(item.qtde or 0) > 0
                }

            self.page.close(dialog)
            self.table_label.update()
            self._update_pre_conta_button()
            self._refresh_total()
            self.total_label.update()
            self._render_products()
            if after_confirm:
                after_confirm()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Atendimento de mesa"),
            content=ft.Column(
                [
                    ft.Column(
                        [
                            ft.Text("Número da mesa", size=13, color="#5C4D3A"),
                            mesa_spin_row,
                            ft.Text("Nome da mesa", size=13, color="#5C4D3A"),
                            nome_input,
                        ],
                        spacing=10,
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.START,
                    ),
                ],
                tight=True,
                width=410,
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.page.close(dialog)),
                ft.FilledButton("Confirmar", on_click=on_confirm),
            ],
        )
        self.page.open(dialog)

    def _open_review_dialog(self, _=None) -> None:
        if not self.table_number:
            self._open_table_dialog()
            return

        items = [item for item in self.order_items.values() if item.qtde > 0]
        using_backend_items = self.current_order_number > 0

        def _to_float(value: Any) -> float:
            if value is None:
                return 0.0
            if isinstance(value, (int, float)):
                return float(value)
            if isinstance(value, str):
                txt = value.strip().replace("R$", "").replace(" ", "")
                if "," in txt and "." in txt and txt.rfind(",") > txt.rfind("."):
                    txt = txt.replace(".", "").replace(",", ".")
                else:
                    txt = txt.replace(",", ".")
                try:
                    return float(txt)
                except ValueError:
                    return 0.0
            return 0.0

        rows = []
        total_review_value = 0.0
        send_items: List[OrderItem] = []

        if using_backend_items:
            pending_items: List[OrderItem] = []
            for item in items:
                baseline_qty = int(self.opened_order_qty_by_product.get(item.product.id_produto, 0) or 0)
                delta_qty = max(0, int(item.qtde or 0) - baseline_qty)
                if delta_qty <= 0:
                    continue
                pending_items.append(
                    OrderItem(
                        product=item.product,
                        qtde=delta_qty,
                        selected_optionals=item.selected_optionals,
                        observacao=item.observacao,
                    )
                )

            if pending_items:
                send_items = pending_items
                for item in pending_items:
                    ops = ", ".join(f"{op.descricao} x{op.qtde}" for op in item.selected_optionals if op.qtde > 0)
                    subtitle = f"{item.qtde} x R$ {self._fmt_currency(item.valor_unitario)}"
                    if ops:
                        subtitle += f" | {ops}"
                    if item.observacao:
                        subtitle += f" | Obs: {item.observacao}"

                    total_review_value += float(item.valor_total)

                    rows.append(
                        ft.ListTile(
                            leading=self._build_image(item.product.foto_url, size=52),
                            title=ft.Text(item.product.descricao_abreviada),
                            subtitle=ft.Text(subtitle, size=13),
                            trailing=ft.Text(
                                f"R$ {self._fmt_currency(item.valor_total)}",
                                weight=ft.FontWeight.BOLD,
                            ),
                        )
                    )
            else:
                try:
                    rows_raw = self.api.get_order_items(self.current_order_number)
                except Exception as ex:
                    self._notify(f"Falha ao obter itens do pedido: {str(ex)}")
                    return

                for item in rows_raw:
                    id_produto = int(item.get("ID_PRODUTO", 0) or item.get("id_produto", 0) or 0)
                    product = next((p for p in self.products if p.id_produto == id_produto), None)

                    descricao = str(
                        item.get("PRODUTO")
                        or item.get("produto")
                        or item.get("DESCRICAO_PRODUTO")
                        or item.get("DESCRICAO")
                        or item.get("descricao")
                        or (product.descricao_abreviada if product else "Item")
                    ).strip()

                    qtde = int(item.get("QTDE", 0) or item.get("qtde", 0) or 0)
                    preco_unitario = _to_float(
                        item.get("PRECO_UNITARIO", 0)
                        or item.get("preco_unitario", 0)
                        or item.get("VALOR_UNITARIO", 0)
                        or item.get("valor_unitario", 0)
                        or 0
                    )
                    valor_total = _to_float(item.get("VALOR_TOTAL", 0) or item.get("valor_total", 0) or 0)
                    if valor_total <= 0 and qtde > 0:
                        valor_total = round(qtde * preco_unitario, 2)
                    if preco_unitario <= 0 and qtde > 0 and valor_total > 0:
                        preco_unitario = round(valor_total / qtde, 2)

                    total_review_value += valor_total

                    obs = str(item.get("OBS_ITEM") or item.get("obs_item") or "").strip()
                    subtitle = f"{qtde} x R$ {self._fmt_currency(preco_unitario)}"
                    if obs:
                        subtitle += f" | Obs: {obs}"

                    rows.append(
                        ft.ListTile(
                            leading=self._build_image(
                                str(item.get("FOTO_PRODUTO") or item.get("foto_produto") or (product.foto_url if product else "")),
                                size=52,
                            ),
                            title=ft.Text(descricao),
                            subtitle=ft.Text(subtitle, size=13),
                            trailing=ft.Text(
                                f"R$ {self._fmt_currency(valor_total)}",
                                weight=ft.FontWeight.BOLD,
                            ),
                        )
                    )

                if not rows:
                    self._notify("Nenhum item encontrado no pedido atual")
                    return

                try:
                    total_backend = self.api.get_total_itens_pedido(self.current_order_number)
                    if total_backend is not None and total_backend >= 0:
                        total_review_value = float(total_backend)
                except Exception:
                    pass
        else:
            if not items:
                self._notify("Nenhum item adicionado")
                return

            send_items = list(items)
            for item in items:
                ops = ", ".join(f"{op.descricao} x{op.qtde}" for op in item.selected_optionals if op.qtde > 0)
                subtitle = f"{item.qtde} x R$ {item.valor_unitario:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
                if ops:
                    subtitle += f" | {ops}"
                if item.observacao:
                    subtitle += f" | Obs: {item.observacao}"

                total_review_value += float(item.valor_total)

                rows.append(
                    ft.ListTile(
                        leading=self._build_image(item.product.foto_url, size=52),
                        title=ft.Text(item.product.descricao_abreviada),
                        subtitle=ft.Text(subtitle, size=13),
                        trailing=ft.Text(
                            f"R$ {item.valor_total:,.2f}".replace(",", "_").replace(".", ",").replace("_", "."),
                            weight=ft.FontWeight.BOLD,
                        ),
                    )
                )

        total_review_label = f"Total: R$ {self._fmt_currency(total_review_value)}"

        is_sending = False
        send_button: ft.FilledButton

        def on_send(e):
            nonlocal is_sending
            if is_sending:
                return

            if not send_items:
                self._notify("Nenhum novo item para enviar à cozinha")
                return

            is_sending = True
            send_button.disabled = True
            send_button.text = "Enviando..."
            send_button.update()

            try:
                numero_pedido = self.api.send_order(self.table_number or 0, self.table_name, send_items)
                self.current_order_number = int(numero_pedido or 0)
                if self.current_order_number > 0:
                    self._snapshot_items_for_pre_conta(self.current_order_number, send_items)
                self.page.close(dialog)
                self.history.append_items([item.product.descricao_abreviada for item in send_items], limit=15)
                self._refresh_recent_buttons()
                self._reset_attendance()
                self._notify("Pedido enviado à cozinha", success=True)
            except Exception as ex:
                self._notify(f"Falha ao enviar pedido: {str(ex)}")
                is_sending = False
                send_button.disabled = False
                send_button.text = "Enviar para cozinha"
                send_button.update()

        send_button_text = "Enviar para cozinha" if send_items else "Sem novos itens"

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Conferência do pedido"),
            content=ft.Column(
                [
                    ft.Text(f"Mesa: {self.table_number} - {self.table_name or '-'}"),
                    ft.Container(ft.Column(rows, scroll=ft.ScrollMode.AUTO, height=320), padding=4),
                        ft.Text(total_review_label, weight=ft.FontWeight.BOLD, size=15),
                ],
                tight=True,
                width=560,
            ),
            actions=[
                ft.TextButton("Fechar", on_click=lambda e: self.page.close(dialog)),
                (send_button := ft.FilledButton(send_button_text, on_click=on_send, disabled=not send_items)),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.open(dialog)

    def _refresh_recent_buttons(self) -> None:
        self.recent_buttons_row.controls.clear()
        for desc in self.history.load()[:15]:
            self.recent_buttons_row.controls.append(
                ft.OutlinedButton(
                    text=desc,
                    style=ft.ButtonStyle(color="#5B3A2C"),
                    on_click=lambda e, text=desc: self._search_from_recent(text),
                )
            )
        self.recent_buttons_row.update()

    def _search_from_recent(self, text: str) -> None:
        self.search_field.value = text
        self.search_field.update()
        self._on_search_change(None)

    def _fmt_currency(self, value: float) -> str:
        """Formata para o padrao brasileiro: 1.234,56"""
        return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    def _refresh_total(self) -> None:
        total = sum(item.valor_total for item in self.order_items.values())
        if self.current_table_total_backend is not None:
            total = float(self.current_table_total_backend)
        self.total_label.value = f"Total: R$ {self._fmt_currency(total)}"

    def _build_pedido_pagamento(self, p: Dict[str, Any]) -> pedidoPagamento:
        """Monta o registro de tb_pedido_pamento a partir de uma entrada da lista de pagamentos."""
        return pedidoPagamento(
            ID_PAGAMENTO=int(p.get("id", 0) or 0),
            NUMERO_PEDIDO=int(self.current_order_number or 0),
            DATA_HORA="",
            FORMA_PAGTO=str(p.get("forma") or ""),
            VALOR_PAGO=float(p.get("valor", 0) or 0),
            ID_CAIXA=0,
            ORIGEM="Mesa",
            ID_PAGAMENTO_LOCAL=int(p.get("id", 0) or 0),
            ID_TERMINAL=0,
            CODIGO_NSU=str(
                p.get("nsu")
                or p.get("autorizacao_codigo")
                or p.get("payment_uniqueid")
                or ""
            ),
            VALOR_PAGO_STONE=float(
                p.get("valor_autorizado")
                if p.get("valor_autorizado") is not None
                else p.get("valor", 0) or 0
            ),
            DATA_AUTORIZACAO="",
            BANDEIRA=str(p.get("bandeira") or ""),
        )

    def _resolve_forma_pagamento(
        self, forma: str, formas_map: Dict[str, Dict[str, Any]]
    ) -> tuple[int, str]:
        """Resolve (ID_FORMA, DESCRICAO_FORMA) cadastrados no backend para a forma selecionada."""
        chave = self._normalize_text(forma or "").replace(" ", "")
        info = formas_map.get(chave)
        if info:
            return int(info.get("ID_FORMA", 0) or 0), str(info.get("DESCRICAO_FORMA") or forma)
        return 0, forma

    def _format_tef_data_autorizacao(self, value: Optional[str]) -> str:
        """Converte o authorization_date_time do superTEF para o formato dd/mm/yyyy HH:MM esperado pelo backend."""
        if not value:
            return "01/01/1901 00:00"
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            return dt.strftime("%d/%m/%Y %H:%M")
        except Exception:
            return "01/01/1901 00:00"

    def _build_pagamento_pedido(
        self, p: Dict[str, Any], formas_map: Dict[str, Dict[str, Any]]
    ) -> pagamentoPedido:
        """Monta o payload exigido por POST /addItemPagamento (insere em tb_pedido_pagamento)."""
        id_forma, descricao_forma = self._resolve_forma_pagamento(str(p.get("forma") or ""), formas_map)

        return pagamentoPedido(
            NUMERO_PEDIDO=int(self.current_order_number or 0),
            ID_PAGAMENTO=0,
            ID_FORMA=id_forma,
            DESCRICAO_FORMA=descricao_forma,
            VALOR_PAGO=float(p.get("valor", 0) or 0),
            CODIGO_AUTORIZACAO=str(p.get("codigo_autorizacao") or ""),
            BANDEIRA=str(p.get("bandeira") or ""),
            DATA_AUTORIZACAO=str(p.get("data_autorizacao") or "01/01/1901 00:00"),
        )

    def _fetch_new_pagamento_id(self, numero_pedido: int, known_ids: set[int]) -> int:
        """Após um INSERT em tb_pedido_pagamento, descobre o ID_PAGAMENTO (autoincrement) gerado pelo backend."""
        try:
            lista = self.api.get_lista_pagamentos(numero_pedido)
        except Exception as ex:
            print(f"[DEBUG] Falha ao buscar ID_PAGAMENTO gerado: {ex}")
            return 0

        candidatos = [
            int(row.get("ID_PAGAMENTO", 0) or 0)
            for row in lista
            if int(row.get("ID_PAGAMENTO", 0) or 0) not in known_ids
        ]
        return max(candidatos) if candidatos else 0

    def _notify(self, text: str, success: bool = False) -> None:
        self.page.snack_bar = ft.SnackBar(
            content=ft.Text(text),
            bgcolor="#2F7C4A" if success else "#8A3E2F",
            duration=3000,
        )
        self.page.snack_bar.open = True
        self.page.update()

    def _on_refresh_cache(self, _) -> None:
        try:
            products_raw, optionals_raw = self.api.get_products_and_optionals()
            self.cache.save(
                self._normalize_products(products_raw),
                self._normalize_optionals(optionals_raw),
            )
            self._load_cache_only()
            self._notify("Cardápio atualizado com sucesso", success=True)
        except Exception as ex:
            self._notify(f"Erro ao baixar cardápio: {str(ex)}")

    def _on_payment_click(self, _) -> None:
        if not self.table_number:
            self._notify("Informe a mesa para abrir o pagamento")
            return

        if self.current_order_number <= 0:
            self._update_pre_conta_button()

        if self.current_order_number <= 0:
            self._notify("Mesa sem número de pedido para pagamento")
            return

        _, subtotal = self._build_pre_conta_rows()
        if subtotal <= 0:
            self._notify("Não foi possível calcular o total do pedido")
            return

        try:
            taxa_percentual = self.api.get_service_fee_percent()
        except Exception:
            taxa_percentual = 10.0

        config = self._load_supertef_config()
        formas_config = [str(v).strip().upper() for v in config.get("formasPagto", []) if str(v).strip()]

        try:
            formas_pagto_backend = self.api.get_formas_pagamento()
        except Exception:
            formas_pagto_backend = []

        formas_map: Dict[str, Dict[str, Any]] = {}
        for item in formas_pagto_backend:
            descricao = str(item.get("DESCRICAO_FORMA") or item.get("descricao_forma") or "").strip()
            if not descricao:
                continue
            chave = self._normalize_text(descricao).replace(" ", "")
            formas_map[chave] = {
                "ID_FORMA": int(item.get("ID_FORMA") or item.get("id_forma") or 0),
                "DESCRICAO_FORMA": descricao,
            }

        if not formas_map:
            print("[DEBUG] listFormaPagto retornou vazio - addItemPagamento usará ID_FORMA=0")

        formas_ui = ["DEBITO", "CREDITO", "PIX", "DINHEIRO", "VOUCHER"]
        for forma in formas_config:
            if forma not in formas_ui:
                formas_ui.append(forma)

        pessoas_spin = ft.TextField(
            value="1",
            text_align=ft.TextAlign.CENTER,
            width=80,
            keyboard_type=ft.KeyboardType.NUMBER,
            border_radius=8,
            label='Pessoas'
        )
        
        forma_pagto = ft.Dropdown(
            label="Forma de pagamento",
            value=formas_ui[0],
            options=[ft.dropdown.Option(v) for v in formas_ui],
            expand=True,
        )
        total_field = ft.TextField(label="Total do pedido", read_only=True, expand=True)
        taxa_servico_field = ft.TextField(label="Taxa de serviço", read_only=True, expand=True)
        valor_pagar_field = ft.TextField(
            label="Valor a pagar",
            expand=True,
        )
        status_field = ft.Text("Adicione pagamentos na lista", size=12, color="#5C4D3A")
        pagamentos_lista_col = ft.Column([], spacing=6, scroll=ft.ScrollMode.AUTO, height=115)
        resumo_pagamentos = ft.Text("", size=12, color="#5C4D3A")
        payment_entries: List[Dict[str, Any]] = []
        next_payment_id = 1
        # Status que indicam que o pagamento NÃO foi persistido em tb_pedido_pagamento
        # (falha ao chamar addItemPagamento, TEF recusado/expirado etc). Entradas nesse
        # estado não podem contar como "cobertura" do total nem liberar o Finalizar mesa.
        FAILURE_STATUSES = {"ERRO_BACKEND", "ERRO_TEF", "ERRO_CONSULTA", "TIMEOUT_TEF"}

        try:
            pagamentos_existentes = self.api.get_lista_pagamentos(self.current_order_number)
        except Exception as ex:
            pagamentos_existentes = []
            print(f"[DEBUG] Falha ao carregar pagamentos já registrados: {ex}")

        for row in pagamentos_existentes:
            valor_pago = float(row.get("VALOR_PAGO", 0) or 0)
            if valor_pago <= 0:
                continue

            codigo_autorizacao = str(row.get("CODIGO_AUTORIZACAO") or "").strip()
            payment_entries.append(
                {
                    "id": next_payment_id,
                    "forma": str(row.get("DESCRICAO_FORMA") or ""),
                    "valor": valor_pago,
                    "is_tef": False,
                    "removed": False,
                    "status": "AUTORIZADO" if codigo_autorizacao else "ADICIONADO_MANUAL",
                    "mensagem": "Já registrado no backend",
                    "payload_backend": {},
                    "id_pagamento_backend": int(row.get("ID_PAGAMENTO", 0) or 0),
                    "codigo_autorizacao": codigo_autorizacao,
                    "bandeira": str(row.get("BANDEIRA") or ""),
                    "data_autorizacao": str(row.get("DATA_AUTORIZACAO") or ""),
                }
            )
            next_payment_id += 1

        valor_editado_manual = False
        valor_mask_digits = ""
        valor_raw_anterior = ""
        taxa_servico_atual = 0.0
        total_geral = 0.0

        def _parse_money(value: str) -> float:
            raw = (value or "").strip().replace("R$", "").replace(" ", "")
            if "," in raw and "." in raw:
                raw = raw.replace(".", "").replace(",", ".")
            elif "," in raw:
                raw = raw.replace(",", ".")
            return float(raw or 0)

        def _recalcular_totais() -> None:
            nonlocal taxa_servico_atual, total_geral, valor_mask_digits, valor_raw_anterior
            pessoas = max(1, int((pessoas_spin.value or "1").strip() or "1"))
            taxa_servico_atual = round(subtotal * (taxa_percentual / 100.0), 2)
            total_geral = round(subtotal + taxa_servico_atual, 2)
            sugerido = round(total_geral / pessoas, 2)

            total_field.value = f"R$ {self._fmt_currency(total_geral)}"
            taxa_servico_field.value = f"R$ {self._fmt_currency(taxa_servico_atual)}"
            if not valor_editado_manual:
                valor_pagar_field.value = self._fmt_currency(sugerido)
                valor_mask_digits = str(int(round(sugerido * 100))) if sugerido > 0 else ""
                valor_raw_anterior = valor_pagar_field.value

            total_field.update()
            taxa_servico_field.update()
            valor_pagar_field.update()

        def _sanitize_pessoas(_):
            raw = (pessoas_spin.value or "").strip()
            if not raw.isdigit() or int(raw) < 1:
                pessoas_spin.value = "1"
            pessoas_spin.update()
            _recalcular_totais()

        def _dec_pessoas(_):
            atual = int(pessoas_spin.value or "1")
            pessoas_spin.value = str(max(1, atual - 1))
            pessoas_spin.update()
            _recalcular_totais()

        def _inc_pessoas(_):
            atual = int(pessoas_spin.value or "1")
            pessoas_spin.value = str(atual + 1)
            pessoas_spin.update()
            _recalcular_totais()

        def _sanitize_valor_input(value: str) -> str:
            cleaned = "".join(ch for ch in (value or "").strip() if ch.isdigit() or ch == ",")
            if cleaned.count(",") > 1:
                first_comma = cleaned.find(",")
                cleaned = cleaned[: first_comma + 1] + cleaned[first_comma + 1 :].replace(",", "")
            return cleaned

        def _on_valor_change(_):
            nonlocal valor_editado_manual, valor_raw_anterior
            raw = (valor_pagar_field.value or "").strip()
            cleaned = _sanitize_valor_input(raw)

            if raw != cleaned:
                valor_pagar_field.value = cleaned
                valor_pagar_field.update()

            valor_editado_manual = bool(cleaned)
            valor_raw_anterior = cleaned

        def _on_valor_validate(_):
            nonlocal valor_editado_manual, valor_mask_digits, valor_raw_anterior
            raw = _sanitize_valor_input(valor_pagar_field.value or "")

            if not raw or raw == ",":
                valor_mask_digits = ""
                valor_raw_anterior = ""
                valor_editado_manual = False
                valor_pagar_field.value = ""
                valor_pagar_field.update()
                return

            if "," in raw:
                int_part, dec_part = raw.split(",", 1)
                int_digits = ("".join(ch for ch in int_part if ch.isdigit())).lstrip("0") or "0"
                dec_digits = "".join(ch for ch in dec_part if ch.isdigit())[:2]
                valor = float(f"{int_digits}.{dec_digits or '0'}")
            else:
                digits = "".join(ch for ch in raw if ch.isdigit())
                valor = int(digits) / 100.0

            valor_mask_digits = str(int(round(valor * 100))) if valor > 0 else ""
            formatado = self._fmt_currency(valor)
            valor_pagar_field.value = formatado
            valor_raw_anterior = formatado
            valor_editado_manual = True
            valor_pagar_field.update()

        def _sugerir_valor_faltante() -> None:
            """Atualiza valor_pagar_field com o que ainda falta pagar na lista."""
            nonlocal valor_editado_manual, valor_mask_digits, valor_raw_anterior
            total_adicionado = round(
                sum(
                    float(p.get("valor", 0) or 0)
                    for p in payment_entries
                    if str(p.get("status") or "") not in FAILURE_STATUSES
                ),
                2,
            )
            faltante = round(max(0.0, total_geral - total_adicionado), 2)
            valor_pagar_field.value = self._fmt_currency(faltante)
            valor_mask_digits = str(int(round(faltante * 100))) if faltante > 0 else ""
            valor_raw_anterior = valor_pagar_field.value
            valor_editado_manual = False
            valor_pagar_field.update()

        def _on_forma_change(_):
            _sugerir_valor_faltante()

        pessoas_spin.on_change = _sanitize_pessoas
        valor_pagar_field.on_change = _on_valor_change
        valor_pagar_field.on_submit = _on_valor_validate
        valor_pagar_field.on_blur = _on_valor_validate
        forma_pagto.on_change = _on_forma_change

        def _totais_pagamentos() -> tuple[float, float]:
            total_adicionado = round(
                sum(
                    float(p.get("valor", 0) or 0)
                    for p in payment_entries
                    if str(p.get("status") or "") not in FAILURE_STATUSES
                ),
                2,
            )
            total_autorizado = round(
                sum(
                    float(p.get("valor", 0) or 0)
                    for p in payment_entries
                    if str(p.get("status") or "") in {"AUTORIZADO", "ADICIONADO_MANUAL"}
                ),
                2,
            )
            return total_adicionado, total_autorizado

        def _render_payment_list() -> None:
            pagamentos_lista_col.controls.clear()

            def _remove_payment(payment_id: int) -> None:
                idx = next((i for i, entry in enumerate(payment_entries) if int(entry.get("id", 0) or 0) == payment_id), -1)
                if idx < 0:
                    return

                entry = payment_entries[idx]
                id_pagamento_backend = int(entry.get("id_pagamento_backend") or 0)

                if id_pagamento_backend > 0:
                    try:
                        self.api.delete_item_pagamento(id_pagamento_backend)
                    except Exception as ex:
                        self._notify(f"Falha ao remover pagamento no backend: {str(ex)}")
                        return

                removed = payment_entries.pop(idx)
                removed["removed"] = True
                status_field.value = f"Pagamento #{payment_id} removido da lista"
                status_field.update()
                _render_payment_list()
                _sugerir_valor_faltante()

            for p in payment_entries:
                forma = str(p.get("forma") or "-")
                valor = float(p.get("valor", 0) or 0)
                status = str(p.get("status") or "-")
                mensagem = str(p.get("mensagem") or "")
                falhou = status in FAILURE_STATUSES
                trailing = f"R$ {self._fmt_currency(valor)} | {status}"
                if mensagem:
                    trailing += f" | {mensagem}"
                if falhou:
                    trailing = "⚠ NÃO GRAVADO NO BACKEND | " + trailing

                pagamentos_lista_col.controls.append(
                    ft.ListTile(
                        title=ft.Text(f"{forma} #{int(p.get('id', 0) or 0)}"),
                        subtitle=ft.Text(
                            trailing,
                            size=12,
                            color="#8A3E2F" if falhou else None,
                            weight=ft.FontWeight.BOLD if falhou else None,
                        ),
                        trailing=ft.IconButton(
                            icon=ft.icons.DELETE_OUTLINE,
                            icon_color="#8A3E2F",
                            tooltip="Remover pagamento",
                            on_click=lambda _, pid=int(p.get("id", 0) or 0): _remove_payment(pid),
                        ),
                    )
                )

            if not pagamentos_lista_col.controls:
                pagamentos_lista_col.controls.append(ft.Text("Nenhum pagamento adicionado", size=12))

            total_adicionado, total_autorizado = _totais_pagamentos()
            faltante_adicionado = max(0.0, total_geral - total_adicionado)
            total_dinheiro = round(
                sum(
                    float(p.get("valor", 0) or 0)
                    for p in payment_entries
                    if str(p.get("forma") or "").strip().upper() == "DINHEIRO"
                    and str(p.get("status") or "") not in FAILURE_STATUSES
                ),
                2,
            )
            troco = max(0.0, total_dinheiro - total_geral)

            resumo_partes = [
                f"Total do pedido: R$ {self._fmt_currency(total_geral)}",
                f"Adicionado: R$ {self._fmt_currency(total_adicionado)}",
                f"Autorizado: R$ {self._fmt_currency(total_autorizado)}",
                f"Falta (lista): R$ {self._fmt_currency(faltante_adicionado)}",
            ]
            if troco > 0:
                resumo_partes.append(f"Troco: R$ {self._fmt_currency(troco)}")

            resumo_pagamentos.value = " | ".join(resumo_partes)

            pagamentos_lista_col.update()
            resumo_pagamentos.update()

        def _on_add_payment(_):
            nonlocal next_payment_id

            forma = (forma_pagto.value or "").strip().upper()
            if not forma:
                self._notify("Selecione a forma de pagamento")
                return

            try:
                valor_pagar = round(_parse_money(valor_pagar_field.value or "0"), 2)
            except Exception:
                self._notify("Valor a pagar inválido")
                return

            if valor_pagar <= 0:
                self._notify("Informe um valor a pagar maior que zero")
                return

            try:
                numero_pessoas = max(1, int((pessoas_spin.value or "1").strip() or "1"))
            except Exception:
                self._notify("Número de pessoas inválido")
                return

            payload_backend: Dict[str, object] = {
                "NUMERO_PEDIDO": int(self.current_order_number or 0),
                "NUMERO_MESA": int(self.table_number or 0),
                "NOME_MESA": self.table_name,
                "FORMA_PAGTO": forma,
                "VALOR_PAGO": float(valor_pagar),
                "NUMERO_PESSOAS": int(numero_pessoas),
                "TAXA_SERVICO": float(taxa_servico_atual),
                "TOTAL_PEDIDO": float(total_geral),
                "ORIGEM": "Mesa",
            }

            payment_entry: Dict[str, Any] = {
                "id": next_payment_id,
                "forma": forma,
                "valor": float(valor_pagar),
                "is_tef": False,
                "removed": False,
                "status": "ADICIONADO_MANUAL",
                "mensagem": "Adicionado na lista",
                "payload_backend": payload_backend,
            }
            next_payment_id += 1
            payment_entries.append(payment_entry)

            forma_norm = self._normalize_text(forma).replace(" ", "")
            formas_tef_norm = {self._normalize_text(v).replace(" ", "") for v in formas_config}

            if forma_norm in formas_tef_norm:
                payment_entry["is_tef"] = True
                payment_entry["status"] = "AGUARDANDO_TEF"
                payment_entry["mensagem"] = "Solicitando TEF"
                try:
                    terminal = superTEF_Client(
                        cliente_chave=str(config.get("cliente_chave") or "").strip(),
                        pos_id=int(config.get("pos_id") or 0),
                        formasPagto=formas_config,
                    )
                    if not terminal.cliente_chave or terminal.pos_id <= 0:
                        raise RuntimeError("Parâmetros de terminal inválidos em superTEF.json")

                    tef = payment_SuperTEF()
                    pedido_pagamento = pedidoPagamento_SuperTEF(
                        NUMERO_PEDIDO=int(self.current_order_number or 0),
                        FORMA_PAGTO=forma,
                        VALOR_PAGO=float(valor_pagar),
                    )
                    payment_uniqueid = tef.solicitaPagamento(pedido_pagamento, terminal)
                except Exception as ex:
                    payment_entry["status"] = "ERRO_TEF"
                    payment_entry["mensagem"] = f"Falha ao iniciar: {str(ex)}"
                    _render_payment_list()
                    status_field.value = "Falha ao iniciar pagamento no TEF"
                    status_field.update()
                    self._notify(f"Erro ao solicitar pagamento: {str(ex)}")
                    return

                payment_entry["payment_uniqueid"] = str(payment_uniqueid)
                payment_entry["payload_backend"]["PAYMENT_UNIQUEID"] = str(payment_uniqueid)
                payment_entry["mensagem"] = f"TEF enviado ({payment_uniqueid})"
                _render_payment_list()
                _sugerir_valor_faltante()
                status_field.value = f"Pagamento #{payment_entry['id']} enviado ao TEF ({payment_uniqueid})"
                status_field.update()
                self.page.run_task(
                    self._poll_supertef_payment,
                    tef,
                    str(payment_uniqueid),
                    float(valor_pagar),
                    payment_entry,
                    _render_payment_list,
                    status_field,
                    formas_map,
                    payment_entries,
                )
                return

            payment_entry["payload_backend"]["STATUS_PAGAMENTO"] = "AUTORIZADO_MANUAL"
            payment_entry["payload_backend"]["MENSAGEM_PAGAMENTO"] = "Forma fora de formasPagto no superTEF.json"

            try:
                self.api.add_item_pagamento(self._build_pagamento_pedido(payment_entry, formas_map))
                known_ids = {int(e.get("id_pagamento_backend") or 0) for e in payment_entries if e is not payment_entry}
                payment_entry["id_pagamento_backend"] = self._fetch_new_pagamento_id(
                    self.current_order_number, known_ids
                )
                status_field.value = f"Pagamento #{payment_entry['id']} adicionado na lista"
            except Exception as ex:
                # Não persistiu em tb_pedido_pagamento: marca a falha para não deixar
                # a mesa parecer "coberta" sem esse valor ter sido de fato gravado.
                payment_entry["status"] = "ERRO_BACKEND"
                payment_entry["mensagem"] = f"Falha ao gravar no backend: {str(ex)}"
                status_field.value = f"Pagamento #{payment_entry['id']} NÃO foi gravado no backend"
                self._notify(f"Falha ao registrar pagamento no backend: {str(ex)}")

            status_field.update()
            _render_payment_list()
            _sugerir_valor_faltante()

        finalizando = False
        finalize_button: ft.FilledButton

        def _on_finalize_table(_):
            nonlocal finalizando
            if finalizando:
                return

            if not payment_entries:
                self._notify("Adicione ao menos um pagamento na lista")
                return

            pendentes = [p for p in payment_entries if str(p.get("status") or "") in FAILURE_STATUSES]
            if pendentes:
                self._notify(
                    "Há pagamento(s) que não foram gravados no backend. "
                    "Remova e tente adicionar novamente antes de finalizar a mesa."
                )
                return

            total_adicionado, total_autorizado = _totais_pagamentos()
            total_ok_autorizado = total_autorizado + 0.009 >= total_geral
            total_ok_lista = total_adicionado + 0.009 >= total_geral

            if not (total_ok_autorizado or total_ok_lista):
                self._notify("A mesa só pode ser finalizada quando o total do pedido for coberto")
                return

            finalizando = True
            finalize_button.disabled = True
            finalize_button.text = "Finalizando..."
            finalize_button.update()

            try:
                numero_pessoas = max(1, int((pessoas_spin.value or "1").strip() or "1"))
                pagamentos_payload: List[pedidoPagamento] = []

                for p in payment_entries:
                    if bool(p.get("removed")) or str(p.get("status") or "") in FAILURE_STATUSES:
                        continue

                    pagamentos_payload.append(self._build_pedido_pagamento(p))

                fechamento = fechamentoMesa(
                    NUMERO_PEDIDO=int(self.current_order_number or 0),
                    NUMERO_PESSOAS=numero_pessoas,
                    TAXA_SERVICO=float(taxa_servico_atual),
                    PAGAMENTOS=pagamentos_payload,
                )

                self.api.send_fechamento_mesa(fechamento)

                self.page.close(dialog)
                self._notify("Mesa finalizada com sucesso", success=True)
                self._reset_attendance()
            except Exception as ex:
                finalizando = False
                finalize_button.disabled = False
                finalize_button.text = "Finalizar mesa"
                finalize_button.update()
                self._notify(f"Falha ao finalizar mesa: {str(ex)}")

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                "Pagamento da mesa",
                style=ft.TextStyle(weight=ft.FontWeight.BOLD, size=14)
            ),
            content=ft.Column(
                [
                    ft.Text(
                        f"Mesa: {self.table_number} - {self.table_name or '-'} | Pedido: {self.current_order_number}",
                        size=13,
                    ),
                    ft.Row(
                        [
                            ft.Container(
                                content=
                                    ft.Column([
                                        ft.Text("-", size=13, color=ft.colors.TRANSPARENT),
                                        total_field
                                    ]), expand=1
                            ),
                            ft.Container(
                                content=
                                    ft.Column([
                                        ft.Text("-", size=13, color=ft.colors.TRANSPARENT),
                                        taxa_servico_field
                                    ]), expand=1
                            )
                        ],
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    ft.Row(
                        [
                            ft.Container(width=232),
                            ft.IconButton(icon=ft.icons.REMOVE_CIRCLE_OUTLINE, on_click=_dec_pessoas, icon_size=24),
                            pessoas_spin,
                            ft.IconButton(icon=ft.icons.ADD_CIRCLE, on_click=_inc_pessoas, icon_size=24),
                            ft.Container(width=232),
                        ],
                        spacing=0,
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    ft.Row(
                        [
                            ft.Container(content=forma_pagto, expand=1),
                            ft.Container(content=valor_pagar_field, expand=1)
                        ],
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.END,
                    ),
                    ft.Row(
                        [
                            ft.Container(
                                content=ft.FilledButton(
                                    "Adicionar",
                                    icon=ft.icons.ADD,
                                    height=40,
                                    on_click=_on_add_payment,
                                    expand=True,
                                ),
                                expand=1,
                            )
                        ]
                    ),
                    ft.Container(content=pagamentos_lista_col, border=ft.border.all(1, "#D9C7AF"), border_radius=8, padding=8),
                    resumo_pagamentos,
                    status_field,
                ],
                tight=True,
                width=640,
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: self.page.close(dialog)),
                (finalize_button := ft.FilledButton("Finalizar mesa", on_click=_on_finalize_table)),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        self.page.open(dialog)
        _recalcular_totais()
        _render_payment_list()
        if payment_entries:
            _sugerir_valor_faltante()

    def _resolve_backend_base_url(self) -> str:
        """Resolve o endereco do backend via cfg/prefServer.json, com fallback
        para o mesa local (127.0.0.1:2005), no mesmo padrao usado pelo
        Zion_PDV_Nativo (frontend/api/server.py)."""
        server = "127.0.0.1"
        port = 2005
        protocol = "http"

        config_path = self.base_dir / "cfg" / "prefServer.json"
        try:
            if config_path.exists():
                raw = json.loads(config_path.read_text(encoding="utf-8"))
                pref = prefServer(**raw)
                server = pref.SERVER
                port = pref.PORT
                protocol = pref.PROTOCOL
        except Exception as ex:
            print(f"[DEBUG] Falha ao ler cfg/prefServer.json, usando default: {ex}")

        return f"{protocol}://{server}:{port}/"

    def _load_supertef_config(self) -> Dict[str, object]:
        config_path = self.base_dir / "superTEF" / "superTEF.json"
        try:
            raw = json.loads(config_path.read_text(encoding="utf-8"))
        except Exception as ex:
            raise RuntimeError(f"Falha ao ler superTEF.json: {str(ex)}")

        formas = raw.get("formasPagto") or []
        if not isinstance(formas, list):
            formas = []

        return {
            "cliente_chave": raw.get("cliente_chave") or "",
            "pos_id": raw.get("pos_id") or 0,
            "formasPagto": [str(v).strip().upper() for v in formas if str(v).strip()],
        }

    def _is_supertef_authorized(self, response: payment_Response, valor_esperado: float) -> bool:
        status = int(getattr(response, "payment_status", 0) or 0)
        message = str(getattr(response, "payment_message", "") or "")
        amount = float(getattr(response.payment_order, "amount", 0) or 0)

        status_autorizado = status in {2, 3, 4, 200}
        mensagem_norm = self._normalize_text(message)
        texto_autorizado = any(
            termo in mensagem_norm
            for termo in ("aprov", "autoriz", "approved", "success", "sucesso")
        )
        valor_total_autorizado = amount + 0.009 >= float(valor_esperado)

        return (status_autorizado or texto_autorizado) and valor_total_autorizado

    async def _poll_supertef_payment(
        self,
        tef: payment_SuperTEF,
        payment_uniqueid: str,
        valor_esperado: float,
        payment_entry: Dict[str, Any],
        refresh_ui: Callable[[], None],
        status_field: ft.Text,
        formas_map: Dict[str, Dict[str, Any]],
        payment_entries: List[Dict[str, Any]],
    ) -> None:
        max_tentativas = 45

        for tentativa in range(1, max_tentativas + 1):
            if bool(payment_entry.get("removed")):
                return
            try:
                response: payment_Response = await asyncio.to_thread(tef.getRespostaPagamento, payment_uniqueid)
                msg = str(getattr(response, "payment_message", "") or "Aguardando retorno")
                status_field.value = f"TEF: {msg} ({tentativa}/{max_tentativas})"
                status_field.update()

                payment_entry["status"] = str(getattr(response, "payment_status", "") or "AGUARDANDO_TEF")
                payment_entry["mensagem"] = msg
                refresh_ui()

                if self._is_supertef_authorized(response, valor_esperado):
                    nsu = str(getattr(response.payment_data, "nsu", "") or "")
                    acquirer_cnpj = str(getattr(response.payment_data, "acquirer_cnpj", "") or "")

                    payment_entry["status"] = "AUTORIZADO"
                    payment_entry["mensagem"] = str(getattr(response, "payment_message", "") or "Autorizado")
                    payment_entry["autorizacao_codigo"] = str(getattr(response.payment_data, "authorization_code", "") or "")
                    payment_entry["nsu"] = nsu
                    payment_entry["bandeira"] = str(getattr(response.payment_data, "brand", "") or "")
                    payment_entry["valor_autorizado"] = float(getattr(response.payment_order, "amount", 0) or 0)
                    payment_entry["codigo_autorizacao"] = f"{nsu}|{acquirer_cnpj}"
                    payment_entry["data_autorizacao"] = self._format_tef_data_autorizacao(
                        getattr(response.payment_data, "authorization_date_time", None)
                    )
                    payload = payment_entry.get("payload_backend") or {}
                    payload["STATUS_PAGAMENTO"] = int(getattr(response, "payment_status", 0) or 0)
                    payload["MENSAGEM_PAGAMENTO"] = str(getattr(response, "payment_message", "") or "")
                    payload["AUTORIZACAO_CODIGO"] = payment_entry["autorizacao_codigo"]
                    payload["NSU"] = payment_entry["nsu"]
                    payload["BANDEIRA"] = payment_entry["bandeira"]
                    payload["VALOR_AUTORIZADO"] = payment_entry["valor_autorizado"]
                    payment_entry["payload_backend"] = payload
                    refresh_ui()
                    self._notify("Pagamento autorizado no TEF", success=True)

                    try:
                        await asyncio.to_thread(
                            self.api.add_item_pagamento,
                            self._build_pagamento_pedido(payment_entry, formas_map),
                        )
                        known_ids = {
                            int(e.get("id_pagamento_backend") or 0)
                            for e in payment_entries
                            if e is not payment_entry
                        }
                        payment_entry["id_pagamento_backend"] = await asyncio.to_thread(
                            self._fetch_new_pagamento_id, self.current_order_number, known_ids
                        )
                    except Exception as ex:
                        # O terminal já autorizou (dinheiro debitado do cliente), mas a gravação em
                        # tb_pedido_pagamento falhou. Não deixa esse valor contar como cobertura da
                        # mesa "de graça" - fica sinalizado para o garçom tentar de novo/avisar o caixa.
                        payment_entry["status"] = "ERRO_BACKEND"
                        payment_entry["mensagem"] = f"Autorizado no TEF, mas falhou ao gravar no backend: {str(ex)}"
                        refresh_ui()
                        self._notify(
                            f"Pagamento autorizado no TEF, mas falhou ao registrar no backend: {str(ex)}"
                        )

                    return
            except Exception as ex:
                payment_entry["status"] = "ERRO_CONSULTA"
                payment_entry["mensagem"] = str(ex)
                refresh_ui()
                status_field.value = f"Falha ao consultar TEF: {str(ex)} ({tentativa}/{max_tentativas})"
                status_field.update()

            await asyncio.sleep(4)

        payment_entry["status"] = "TIMEOUT_TEF"
        payment_entry["mensagem"] = "Tempo de espera esgotado"
        refresh_ui()
        status_field.value = "Tempo de espera esgotado para autorização no TEF"
        status_field.update()

    def _update_pre_conta_button(self) -> None:
        """Habilita o botão pré-conta se a mesa já possui itens consumidos no backend."""
        if not self.table_number:
            self.current_order_number = 0
            self.btn_pre_conta.disabled = True
            self.btn_pre_conta.update()
            return

        tem_consumo, numero_pedido = self.api.mesa_tem_consumo(self.table_number)
        self.current_order_number = int(numero_pedido or 0)
        self.btn_pre_conta.disabled = not tem_consumo
        self.btn_pre_conta.update()

    def _snapshot_items_for_pre_conta(self, order_number: int, items: List[OrderItem]) -> None:
        snapshot: List[Dict[str, object]] = []
        for item in items:
            if item.qtde <= 0:
                continue
            ops = ", ".join(f"{op.descricao} x{op.qtde}" for op in item.selected_optionals if op.qtde > 0)
            subtitle = f"{item.qtde} x R$ {self._fmt_currency(item.valor_unitario)}"
            if ops:
                subtitle += f" | {ops}"
            if item.observacao:
                subtitle += f" | Obs: {item.observacao}"
            snapshot.append(
                {
                    "descricao": item.product.descricao_abreviada,
                    "foto_url": item.product.foto_url,
                    "subtitle": subtitle,
                    "valor_total": float(item.valor_total),
                }
            )
        self.pre_conta_items_by_order[order_number] = snapshot
        self._trim_pre_conta_snapshots()

    def _trim_pre_conta_snapshots(self) -> None:
        """Mantem em memoria apenas os ultimos snapshots de pre-conta."""
        excesso = len(self.pre_conta_items_by_order) - self._PRE_CONTA_SNAPSHOT_LIMIT
        if excesso <= 0:
            return
        for key in list(self.pre_conta_items_by_order.keys())[:excesso]:
            self.pre_conta_items_by_order.pop(key, None)

    def _build_pre_conta_rows_from_backend(self) -> tuple[List[ft.Control], float]:
        rows_raw = self.api.get_order_items(self.current_order_number)
        if not rows_raw:
            return [], 0.0

        rows: List[ft.Control] = []
        subtotal = 0.0

        for item in rows_raw:
            id_produto = int(item.get("ID_PRODUTO", 0) or item.get("id_produto", 0) or 0)
            product = next((p for p in self.products if p.id_produto == id_produto), None)

            descricao = str(
                item.get("PRODUTO")
                or item.get("produto")
                or item.get("DESCRICAO_PRODUTO")
                or item.get("DESCRICAO")
                or item.get("descricao")
                or (product.descricao_abreviada if product else "Item")
            ).strip()

            qtde = int(item.get("QTDE", 0) or item.get("qtde", 0) or 0)
            preco_unitario = float(
                item.get("PRECO_UNITARIO", 0)
                or item.get("preco_unitario", 0)
                or item.get("VALOR_UNITARIO", 0)
                or item.get("valor_unitario", 0)
                or 0
            )
            valor_total = float(item.get("VALOR_TOTAL", 0) or item.get("valor_total", 0) or 0)
            if valor_total <= 0 and qtde > 0:
                valor_total = round(qtde * preco_unitario, 2)
            if preco_unitario <= 0 and qtde > 0 and valor_total > 0:
                preco_unitario = round(valor_total / qtde, 2)
            subtotal += valor_total

            obs = str(item.get("OBS_ITEM") or item.get("obs_item") or "").strip()
            subtitle = f"{qtde} x R$ {self._fmt_currency(preco_unitario)}"
            if obs:
                subtitle += f" | Obs: {obs}"

            rows.append(
                ft.ListTile(
                    leading=self._build_image(
                        str(item.get("FOTO_PRODUTO") or item.get("foto_produto") or (product.foto_url if product else "")),
                        size=52,
                    ),
                    title=ft.Text(descricao),
                    subtitle=ft.Text(subtitle, size=13),
                    trailing=ft.Text(
                        f"R$ {self._fmt_currency(valor_total)}",
                        weight=ft.FontWeight.BOLD,
                    ),
                )
            )

        return rows, subtotal

    def _build_pre_conta_rows(self) -> tuple[List[ft.Control], float]:
        try:
            rows_backend, subtotal_backend = self._build_pre_conta_rows_from_backend()
            if rows_backend:
                return rows_backend, subtotal_backend
        except Exception:
            pass

        items = [item for item in self.order_items.values() if item.qtde > 0]
        if items:
            rows: List[ft.Control] = []
            subtotal = 0.0
            for item in items:
                subtotal += float(item.valor_total)
                ops = ", ".join(f"{op.descricao} x{op.qtde}" for op in item.selected_optionals if op.qtde > 0)
                subtitle = f"{item.qtde} x R$ {self._fmt_currency(item.valor_unitario)}"
                if ops:
                    subtitle += f" | {ops}"
                if item.observacao:
                    subtitle += f" | Obs: {item.observacao}"

                rows.append(
                    ft.ListTile(
                        leading=self._build_image(item.product.foto_url, size=52),
                        title=ft.Text(item.product.descricao_abreviada),
                        subtitle=ft.Text(subtitle, size=13),
                        trailing=ft.Text(
                            f"R$ {self._fmt_currency(item.valor_total)}",
                            weight=ft.FontWeight.BOLD,
                        ),
                    )
                )
            return rows, subtotal

        snapshot = self.pre_conta_items_by_order.get(self.current_order_number, [])
        if snapshot:
            rows: List[ft.Control] = []
            subtotal = 0.0
            for item in snapshot:
                valor_total = float(item.get("valor_total", 0) or 0)
                subtotal += valor_total
                rows.append(
                    ft.ListTile(
                        leading=self._build_image(str(item.get("foto_url") or ""), size=52),
                        title=ft.Text(str(item.get("descricao") or "Item")),
                        subtitle=ft.Text(str(item.get("subtitle") or ""), size=13),
                        trailing=ft.Text(
                            f"R$ {self._fmt_currency(valor_total)}",
                            weight=ft.FontWeight.BOLD,
                        ),
                    )
                )
            return rows, subtotal

        return [ft.Text("Itens não disponíveis para conferência desta pré-conta.", size=13)], 0.0

    def _open_pre_conta_dialog(self, _=None) -> None:
        if not self.table_number:
            self._notify("Informe a mesa para abrir a pré-conta")
            return
        if self.current_order_number <= 0:
            self._notify("Mesa sem número de pedido para imprimir pré-conta")
            return

        rows, subtotal = self._build_pre_conta_rows()

        try:
            taxa_percentual = self.api.get_service_fee_percent()
        except Exception:
            taxa_percentual = 10.0

        pessoas_spin = ft.TextField(
            value="1",
            text_align=ft.TextAlign.CENTER,
            width=80,
            keyboard_type=ft.KeyboardType.NUMBER,
            border_radius=8,
        )
        taxa_servico_field = ft.TextField(read_only=True, width=80)
        resumo_totais = ft.Text("", size=14, weight=ft.FontWeight.W_600)
        taxa_servico_atual = 0.0

        def _recalcular_totais() -> None:
            nonlocal taxa_servico_atual
            pessoas = max(1, int((pessoas_spin.value or "1").strip() or "1"))
            taxa_servico_atual = round(subtotal * (taxa_percentual / 100.0), 2)
            total_geral = subtotal + taxa_servico_atual
            valor_por_pessoa = total_geral / pessoas

            taxa_servico_field.value = f"R$ {self._fmt_currency(taxa_servico_atual)}"
            resumo_totais.value = (
                f"Total do pedido: R$ {self._fmt_currency(total_geral)}\n"
                f"Por pessoa: R$ {self._fmt_currency(valor_por_pessoa)}"
            )
            taxa_servico_field.update()
            resumo_totais.update()

        def _sanitize_pessoas(_):
            raw = (pessoas_spin.value or "").strip()
            if not raw.isdigit() or int(raw) < 1:
                pessoas_spin.value = "1"
            pessoas_spin.update()
            _recalcular_totais()

        def _dec_pessoas(_):
            current = int(pessoas_spin.value or "1")
            pessoas_spin.value = str(max(1, current - 1))
            pessoas_spin.update()
            _recalcular_totais()

        def _inc_pessoas(_):
            current = int(pessoas_spin.value or "1")
            pessoas_spin.value = str(current + 1)
            pessoas_spin.update()
            _recalcular_totais()

        pessoas_spin.on_change = _sanitize_pessoas

        printing = False
        print_button: ft.FilledButton

        def _on_print(_):
            nonlocal printing
            if printing:
                return
            printing = True
            print_button.disabled = True
            print_button.text = "Imprimindo..."
            print_button.update()
            try:
                numero_pessoas = max(1, int((pessoas_spin.value or "1").strip() or "1"))
                self.api.imprime_pre_conta_servico(
                    self.current_order_number,
                    taxa_servico_atual,
                    numero_pessoas,
                )
                self.page.close(dialog)
                self._notify("Pré-conta enviada para impressão", success=True)
            except Exception as ex:
                printing = False
                print_button.disabled = False
                print_button.text = "Imprimir pré-conta"
                print_button.update()
                self._notify(f"Erro ao imprimir pré-conta: {str(ex)}")

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                "Pré-conta para conferência",
                style=ft.TextStyle(
                    size=14,
                    weight=ft.FontWeight.BOLD,
                )
            ),
            content=ft.Column(
                [
                    ft.Text(f"Mesa: {self.table_number} - {self.table_name or '-'} | Pedido: {self.current_order_number}"),
                    ft.Container(ft.Column(rows, scroll=ft.ScrollMode.AUTO, height=250), padding=4),
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text("        Nº de pessoas", size=13, color="#5C4D3A"),
                                    ft.Row(
                                        [
                                            ft.IconButton(icon=ft.icons.REMOVE_CIRCLE_OUTLINE, on_click=_dec_pessoas, icon_size=26),
                                            pessoas_spin,
                                            ft.IconButton(icon=ft.icons.ADD_CIRCLE, on_click=_inc_pessoas, icon_size=26),
                                        ],
                                        alignment=ft.MainAxisAlignment.START,
                                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                        spacing=0,
                                    ),
                                ],
                                tight=True,
                            ),
                            ft.Column(
                                [
                                    ft.Text("Tx serviço", size=13, color="#5C4D3A"),
                                    taxa_servico_field
                                ], 
                                tight=True
                            )
                        ],
                        alignment=ft.MainAxisAlignment.END,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                        spacing=5,
                    ),
                    resumo_totais,
                    ft.Row(
                        [
                            ft.TextButton("Fechar", on_click=lambda e: self.page.close(dialog)),
                            (print_button := ft.FilledButton("Imprimir", icon=ft.icons.PRINT, on_click=_on_print)),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ],
                tight=True,
                width=620,
            ),
            actions=[],
        )

        self.page.open(dialog)
        _recalcular_totais()

    def _on_print_pre_conta(self, _=None) -> None:
        self._open_pre_conta_dialog()


    def _reset_attendance(self) -> None:
        self.order_items.clear()
        self.opened_order_qty_by_product = {}
        self.table_number = None
        self.table_name = ""
        self.current_table_total_backend = None
        self.table_label.value = "Mesa não informada"
        self.btn_pre_conta.disabled = True
        self.btn_pre_conta.update()
        self.search_field.value = ""
        self.filtered_products = list(self.products)
        self._page_index = 0
        self._render_products()

    def _update_system_info(self) -> None:
        self.system_label.value = "Zion | Atendimento de mesa"
        self.page.update()

