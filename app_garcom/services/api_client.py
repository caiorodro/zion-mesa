from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import requests

from models.appGarcom import appGarcom
from models.domain import OrderItem
from models.fechamentoMesa import fechamentoMesa
from models.filtroIDPagamento import filtroIDPagamento
from models.filtroNumeroPedido import filtroNumeroPedido
from models.pagamentoPedido import pagamentoPedido
from models.preContaServico import preContaServico
from models.pedido import Pedido, itemPedido


class BackendClient:
    def __init__(self, base_url: str, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/") + "/"
        self.timeout = timeout

    def _getData(self, endpoint: str,  params: Dict[str, Any] | None = None) -> Any:
        resp = requests.get(f"{self.base_url}{endpoint.lstrip('/')}", json=params)
        resp.raise_for_status()
        return resp.json()
    
    def _get(self, endpoint: str, params: Dict[str, Any] | None = None) -> requests.Response:
        return requests.get(f"{self.base_url}{endpoint.lstrip('/')}", params=params, timeout=self.timeout)

    def _post(self, endpoint: str, payload: Dict[str, Any]) -> requests.Response:
        return requests.post(f"{self.base_url}{endpoint.lstrip('/')}", json=payload, timeout=self.timeout)

    def _unwrap_products_payload(self, payload: Any) -> List[Dict[str, Any]]:
        if isinstance(payload, list) and payload and isinstance(payload[0], dict):
            message = payload[0].get("message")
            if isinstance(message, str) and message.strip():
                try:
                    decoded = json.loads(message)
                    if isinstance(decoded, list):
                        return decoded
                except json.JSONDecodeError:
                    pass

        if isinstance(payload, list):
            return [row for row in payload if isinstance(row, dict)]

        return []

    def _unwrap_optionals_payload(self, payload: Any) -> List[Dict[str, Any]]:
        return self._unwrap_products_payload(payload)

    def _unwrap_order_items_payload(self, payload: Any) -> List[Dict[str, Any]]:
        if isinstance(payload, dict):
            for key in ("itens", "ITENS", "items", "ITEMS", "data", "DATA"):
                value = payload.get(key)
                if isinstance(value, list):
                    return [row for row in value if isinstance(row, dict)]

        if isinstance(payload, list) and payload and isinstance(payload[0], dict):
            message = payload[0].get("message")
            if isinstance(message, str) and message.strip():
                try:
                    decoded = json.loads(message)
                    if isinstance(decoded, list):
                        return [row for row in decoded if isinstance(row, dict)]
                except json.JSONDecodeError:
                    pass

        if isinstance(payload, list):
            return [row for row in payload if isinstance(row, dict)]

        return []

    def _parse_percentage_value(self, value: Any) -> float:
        if isinstance(value, str):
            value = value.strip().replace("%", "").replace(".", "").replace(",", ".")
        pct = float(value or 0)
        # Se vier em fracao (0.1), converte para percentual (10.0)
        if 0 < pct <= 1:
            pct = pct * 100
        return max(0.0, pct)

    def _parse_money_value(self, value: Any) -> Optional[float]:
        if value is None:
            return None

        if isinstance(value, (int, float)):
            return float(value)

        if not isinstance(value, str):
            return None

        text = value.strip().replace("R$", "").replace(" ", "")
        if not text:
            return None

        if "," in text and "." in text:
            # Assume Brazilian format when both separators are present.
            if text.rfind(",") > text.rfind("."):
                text = text.replace(".", "").replace(",", ".")
            else:
                text = text.replace(",", "")
        else:
            text = text.replace(",", ".")

        try:
            return float(text)
        except ValueError:
            return None

    def _parse_consumo_mesa_payload(self, payload: Any) -> Tuple[bool, int, Optional[float]]:
        if isinstance(payload, bool):
            return payload, 0, None

        row: Dict[str, Any] = {}

        if isinstance(payload, list):
            if not payload:
                return False, 0, None
            row = payload[0] if isinstance(payload[0], dict) else {}
        elif isinstance(payload, dict):
            row = payload
        else:
            return False, 0, None

        numero_pedido = int(
            row.get("NUMERO_PEDIDO", 0)
            or row.get("numero_pedido", 0)
            or 0
        )

        total_produtos: Optional[float] = None
        for key in (
            "TOTAL_PEDIDO",
            "total_pedido",
            "TOTAL_PRODUTOS",
            "total_produtos",
            "VALOR_TOTAL",
            "valor_total",
            "VALOR_TOTAL_PRODUTOS",
            "valor_total_produtos",
        ):
            parsed = self._parse_money_value(row.get(key))
            if parsed is not None:
                total_produtos = parsed
                break

        has_flag: Optional[bool] = None
        for key in (
            "tem_consumo",
            "TEM_CONSUMO",
            "QUANTIDADE",
            "quantidade",
            "TOTAL_ITENS",
            "total_itens",
        ):
            val = row.get(key)
            if val is not None:
                has_flag = bool(val)
                break

        if has_flag is not None:
            return has_flag, numero_pedido, total_produtos

        if total_produtos is not None:
            return total_produtos > 0, numero_pedido, total_produtos

        return numero_pedido > 0, numero_pedido, None

    def _extract_optionals_from_products(self, products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        optionals: List[Dict[str, Any]] = []

        for row in products:
            product_id = (
                row.get("ID_PRODUTO")
                or row.get("id_produto")
                or row.get("produto_id")
                or 0
            )

            if row.get("ID_OPCIONAL") or row.get("id_opcional"):
                optional_row = dict(row)
                if not optional_row.get("ID_PRODUTO") and not optional_row.get("id_produto"):
                    optional_row["ID_PRODUTO"] = product_id
                optionals.append(optional_row)

            nested_candidates = [
                row.get("OPCIONAIS"),
                row.get("OPCIONAIS_PRODUTO"),
                row.get("LISTA_OPCIONAIS"),
                row.get("OPTIONALS"),
                row.get("optionals"),
            ]

            for nested in nested_candidates:
                if isinstance(nested, str):
                    try:
                        nested = json.loads(nested)
                    except json.JSONDecodeError:
                        nested = None

                if not isinstance(nested, list):
                    continue

                for item in nested:
                    if not isinstance(item, dict):
                        continue
                    optional_row = dict(item)
                    if not optional_row.get("ID_PRODUTO") and not optional_row.get("id_produto"):
                        optional_row["ID_PRODUTO"] = product_id
                    optionals.append(optional_row)

        return optionals

    def get_products_and_optionals(self) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        # Preferred endpoint: get_Lista_Produtos_Cardapio_Digital (includes photos/prices/optionals)
        try:
            resp_products = self._get("get_Lista_Produtos_Cardapio_Digital")
            resp_products.raise_for_status()
            payload = resp_products.json()
            products = self._unwrap_products_payload(payload)
            optionals = self._extract_optionals_from_products(products)

            if not optionals:
                for endpoint in (
                    "garcom/produto-opcional",
                    "get_Lista_Produto_Opcional",
                    "get_Lista_Produtos_Opcionais",
                    "get_Lista_de_Opcionais",
                    "get_Lista_Opcionais",
                ):
                    try:
                        resp_optionals = self._get(endpoint)
                        resp_optionals.raise_for_status()
                        optionals = self._unwrap_optionals_payload(resp_optionals.json())
                        if optionals:
                            break
                    except Exception:
                        continue

            return products, optionals
        except Exception:
            pass

        # Legacy fallback returns basic product combo used by existing mesa app.
        resp_products = self._get("get_Lista_de_Produtos")
        resp_products.raise_for_status()
        payload = resp_products.json()
        products = self._unwrap_products_payload(payload)
        optionals: List[Dict[str, Any]] = []

        for endpoint in (
            "garcom/produto-opcional",
            "get_Lista_Produto_Opcional",
            "get_Lista_Produtos_Opcionais",
            "get_Lista_de_Opcionais",
            "get_Lista_Opcionais",
        ):
            try:
                resp_optionals = self._get(endpoint)
                resp_optionals.raise_for_status()
                optionals = self._unwrap_optionals_payload(resp_optionals.json())
                if optionals:
                    break
            except Exception:
                continue

        return products, optionals

    def resolve_consumidor_final(self) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        cliente_resp = self._get("buscaCliente", {"FILTRO": "CONSUMIDOR FINAL"})
        cliente_resp.raise_for_status()
        clientes = cliente_resp.json()
        if not clientes:
            raise RuntimeError("Cliente CONSUMIDOR FINAL nao encontrado no backend")

        cliente = clientes[0]
        endereco_resp = self._get(
            "buscaEndereco",
            {"ID_CLIENTE": int(cliente["ID_CLIENTE"]), "FILTRO": ""},
        )
        endereco_resp.raise_for_status()
        enderecos = endereco_resp.json()
        if not enderecos:
            raise RuntimeError("Endereco do cliente CONSUMIDOR FINAL nao encontrado")

        return cliente, enderecos[0]

    def mesa_tem_consumo(self, mesa: int) -> Tuple[bool, int]:
        """Retorna (tem_consumo, numero_pedido) da mesa consultada."""
        tem_consumo, numero_pedido, _ = self.consulta_consumo_mesa(mesa)
        return tem_consumo, numero_pedido

    def consulta_consumo_mesa(self, mesa: int) -> Tuple[bool, int, Optional[float]]:
        """Retorna (tem_consumo, numero_pedido, total_produtos) da mesa consultada."""
        try:
            resp = self._get("consultaConsumoMesa", {"MESA": mesa})
            resp.raise_for_status()
            return self._parse_consumo_mesa_payload(resp.json())
        except Exception:
            return False, 0, None

    def imprime_pre_conta(self, numero_pedido: int) -> None:
        """Solicita ao backend a impressão da pré-conta da mesa."""
        resp = self._post(
            "imprimePreConta", 
            {
                "NUMERO_PEDIDO": int(numero_pedido or 0),
                "ADICIONAL": 0,
                "DESCONTO": 0
            }
        )
        resp.raise_for_status()

    def imprime_pre_conta_servico(
        self,
        numero_pedido: int,
        taxa_servico: float,
        numero_pessoas: int,
    ) -> None:
        payload = preContaServico(
            NUMERO_PEDIDO=int(numero_pedido or 0),
            TAXA_SERVICO=float(taxa_servico or 0.0),
            NUMERO_PESSOAS=max(1, int(numero_pessoas or 1)),
        ).to_dict()
        resp = self._post("imprimePreContaServico", payload)
        resp.raise_for_status()

    def get_order_items(self, numero_pedido: int) -> List[Dict[str, Any]]:
        """Busca itens de um pedido para exibir na conferência da pré-conta."""
        payload = self._getData(
            "getItensPedido", 
            filtroNumeroPedido(
                NUMERO_PEDIDO=int(numero_pedido or 0)
            ).__dict__
        )
        return self._unwrap_order_items_payload(payload)

    def get_total_itens_pedido(self, numero_pedido: int) -> Optional[float]:
        """Busca o total atual dos itens de um pedido no backend."""
        pedido = int(numero_pedido or 0)
        if pedido <= 0:
            return None

        payload: Any = None

        # Prioriza contrato legado já usado no projeto para endpoints get*Pedido.
        try:
            payload = self._getData(
                "getTotalItensPedido",
                filtroNumeroPedido(NUMERO_PEDIDO=pedido).__dict__,
            )
        except Exception:
            payload = None

        # Fallback para API em querystring.
        if payload is None:
            try:
                resp = self._get("getTotalItensPedido", {"NUMERO_PEDIDO": pedido})
                resp.raise_for_status()
                payload = resp.json()
            except Exception:
                return None

        candidates: List[Any] = []
        if isinstance(payload, dict):
            for key in (
                "TOTAL_ITENS_PEDIDO",
                "total_itens_pedido",
                "TOTAL_ITENS",
                "total_itens",
                "TOTAL_PEDIDO",
                "total_pedido",
                "VALOR_TOTAL",
                "valor_total",
                "total",
                "TOTAL",
            ):
                if key in payload:
                    candidates.append(payload.get(key))
        elif isinstance(payload, list):
            if payload and isinstance(payload[0], dict):
                first = payload[0]
                for key in (
                    "TOTAL_ITENS_PEDIDO",
                    "total_itens_pedido",
                    "TOTAL_ITENS",
                    "total_itens",
                    "TOTAL_PEDIDO",
                    "total_pedido",
                    "VALOR_TOTAL",
                    "valor_total",
                    "total",
                    "TOTAL",
                ):
                    if key in first:
                        candidates.append(first.get(key))
            elif payload:
                candidates.append(payload[0])
        else:
            candidates.append(payload)

        for candidate in candidates:
            parsed = self._parse_money_value(candidate)
            if parsed is not None:
                return float(parsed)

        return None

    def get_service_fee_percent(self) -> float:
        """Obtém o percentual da taxa de serviço no backend."""
        payload: Any
        try:
            resp = self._get("getTaxaServico")
            resp.raise_for_status()
            payload = resp.json()
        except Exception:
            payload = self._getData("getTaxaServico")

        if isinstance(payload, (int, float, str)):
            return self._parse_percentage_value(payload)

        if isinstance(payload, dict):
            for key in (
                "PERCENTUAL_SERVICO",
                "percentual_servico",
                "TAXA_SERVICO",
                "taxa_servico",
                "PERCENTUAL",
                "percentual",
                "VALOR",
                "valor",
            ):
                if payload.get(key) is not None:
                    return self._parse_percentage_value(payload.get(key))

        if isinstance(payload, list) and payload:
            first = payload[0]
            if isinstance(first, dict):
                for key in (
                    "PERCENTUAL_SERVICO",
                    "percentual_servico",
                    "TAXA_SERVICO",
                    "taxa_servico",
                    "PERCENTUAL",
                    "percentual",
                    "VALOR",
                    "valor",
                ):
                    if first.get(key) is not None:
                        return self._parse_percentage_value(first.get(key))

        raise RuntimeError("Formato inválido em getTaxaServico")

    def ensure_mesa(self, mesa: int, nome_mesa: str) -> None:
        resp = self._post("abreNovaMesa", {"MESA": mesa, "NOME_MESA": nome_mesa})
        if resp.status_code in (200, 201):
            return
        if "em uso" in resp.text.lower():
            return
        resp.raise_for_status()

    def open_consumo_mesa(
        self,
        mesa: int,
        nome_mesa: str,
        cliente: Dict[str, Any],
        endereco: Dict[str, Any],
    ) -> Dict[str, Any]:
        now = datetime.now().strftime("%d/%m/%Y %H:%M")
        payload = {
            "NUMERO_PEDIDO": 0,
            "NUMERO_MESA": mesa,
            "DATA_HORA": now,
            "ID_CLIENTE": int(cliente["ID_CLIENTE"]),
            "NOME_CLIENTE": cliente.get("NOME_CLIENTE", "CONSUMIDOR FINAL"),
            "ENDERECO_CLIENTE": endereco.get("ENDERECO", ""),
            "BAIRRO_CLIENTE": endereco.get("BAIRRO", ""),
            "TELEFONE_CLIENTE": cliente.get("TELEFONE_CLIENTE", ""),
            "ID_ENDERECO": int(endereco["ID_ENDERECO"]),
            "ORIGEM": "Mesa",
            "STATUS_PEDIDO": 3,
            "ID_CAIXA": 0,
            "PERCENTUAL_SERVICO": 0,
        }
        resp = self._post("abreConsumoMesa", payload)
        resp.raise_for_status()
        return resp.json()

    def send_order(
        self,
        mesa: int,
        nome_mesa: str,
        order_items: List[OrderItem],
    ) -> int:
        numero_pedido = self._send_with_full_contract(mesa, nome_mesa, order_items)
        if numero_pedido <= 0:
            raise RuntimeError("Backend nao retornou NUMERO_PEDIDO valido no postPedidoGarcom")
        return numero_pedido

    def _send_with_full_contract(
        self,
        mesa: int,
        nome_mesa: str,
        order_items: List[OrderItem],
    ) -> int:
        total_produtos = round(sum(item.valor_total for item in order_items if item.qtde > 0), 2)

        pedido_obj = Pedido(
            NUMERO_PEDIDO=0,
            DATA_HORA=datetime.now().strftime("%d/%m/%Y %H:%M"),
            DATA_ENTREGA="",
            DATA_HORA_AGENDA="",
            TEMPO_ENTREGA="",
            TEMPO_RETIRADA_LOJA="",
            TEMPO_MOTOBOY_CAMINHO="",
            ID_CLIENTE=0,
            ID_ENDERECO=0,
            CPF="ISENTO",
            IE="",
            NOME_CLIENTE="CONSUMIDOR FINAL",
            ENDERECO_CLIENTE="",
            BAIRRO_CLIENTE="",
            TELEFONE_CLIENTE="",
            LATITUDE=0.0,
            LONGITUDE=0.0,
            ORIGEM="Mesa",
            ID_CAIXA=0,
            STATUS_PEDIDO=3,
            NUMERO_PESSOAS=1,
            NUMERO_VENDA=0,
            TIPO_ADICIONAL="R$",
            TOTAL_PRODUTOS=total_produtos,
            TROCO=0.0,
            DESCONTO=0.0,
            ADICIONAL=0.0,
            TAXA_ENTREGA=0.0,
            TOTAL_PEDIDO=total_produtos,
            MOTIVO_DEVOLUCAO="",
            ID_TRANSPORTE=0,
            INFO_ADICIONAL="",
            NUMERO_PEDIDO_ZE_DELIVERY=0,
            NUMERO_PEDIDO_DELIVERY=0,
            NUMERO_PEDIDO_LALAMOVE="",
            NUMERO_PEDIDO_IFOOD="",
            ID_PEDIDO_IFOOD="",
            TIPO_PEDIDO_IFOOD=0,
            CODIGO_IDENTIFICACAO_IFOOD="",
            ORDER_NUMBER_GOOMER=0,
            ID_PEDIDO_GOOMER=0,
            ORDER_NUMBER_WABIZ=0,
            INTERNAL_KEY_WABIZ="",
            ORDER_NUMBER_RAPPI=0,
            REQUEST_ID_FATTORINO="",
            INTERNAL_KEY_ZION="",
            MOTIVO_CANCELAMENTO="",
            COMENTARIOS_AVALIACAO="",
            NOTA_AVALIACAO=0,
            ORDEM_ROTEIRO=0,
            TEMPO_ATENDIMENTO_ROBO="",
            TEMPO_ENTREGA_PEDIDO="",
            ID_PEDIDO_LOCAL=0,
            ID_TERMINAL=0,
            NUMERO_MESA=str(mesa),
            NOME_MESA=nome_mesa,
            IMPRESSAO_COZINHA=1,
        )

        itens_payload: List[itemPedido] = []
        for item in order_items:
            if item.qtde <= 0:
                continue
            optionals_text = ", ".join(
                f"{op.descricao} x{op.qtde} ({op.valor_opcional:.2f})"
                for op in item.selected_optionals
                if op.qtde > 0
            )
            obs_parts = [item.observacao.strip()]
            if optionals_text:
                obs_parts.append(f"Opcionais: {optionals_text}")
            obs = " | ".join(part for part in obs_parts if part)

            row = itemPedido(
                NUMERO_PEDIDO=0,
                NUMERO_ITEM=0,
                CODIGO_PRODUTO='',
                ID_PRODUTO=item.product.id_produto,
                ID_TRIBUTO=item.product.id_tributo,
                QTDE=int(item.qtde),
                PRECO_UNITARIO=float(item.valor_unitario),
                VALOR_TOTAL=float(item.valor_total),
                OBS_ITEM=obs,
                ID_ITEM_LOCAL=0,
                ID_TERMINAL=0
            )
            itens_payload.append(row)

        payload_obj = appGarcom(pedido=pedido_obj, itens=itens_payload)
        payload = payload_obj.to_dict()
        print("[DEBUG] POST /postPedidoGarcom")
        resp = self._post("postPedidoGarcom", payload)

        if resp.status_code == 422:
            detail = (resp.text or "").strip()
            print(f"[DEBUG] resposta 422: {detail}")
            raise RuntimeError(
                "postPedidoGarcom retornou 422 Unprocessable Entity. "
                f"Detalhe: {detail[:300]}"
            )

        resp.raise_for_status()
        data = resp.json() if resp.content else {}
        return int(data)

    def get_formas_pagamento(self) -> List[Dict[str, Any]]:
        """Busca em tb_forma_pagto a lista de formas de pagamento cadastradas (ID_FORMA/DESCRICAO_FORMA)."""
        try:
            payload = self._getData("listFormaPagto", {"NOME": ""})
        except Exception as ex:
            print(f"[DEBUG] listFormaPagto falhou: {ex}")
            return []

        rows = self._unwrap_products_payload(payload)
        if rows:
            return rows

        # Fallback: payload pode vir como {"message": [...]} sem a lista externa.
        if isinstance(payload, dict):
            message = payload.get("message")
            if isinstance(message, list):
                decoded_rows: List[Dict[str, Any]] = []
                for item in message:
                    if isinstance(item, str):
                        try:
                            decoded = json.loads(item)
                        except json.JSONDecodeError:
                            continue
                        if isinstance(decoded, dict):
                            decoded_rows.append(decoded)
                    elif isinstance(item, dict):
                        decoded_rows.append(item)
                return decoded_rows

        return []

    def add_item_pagamento(self, pagamento: pagamentoPedido) -> None:
        """Insere um pagamento em tb_pedido_pagamento assim que registrado/autorizado (POST /addItemPagamento)."""
        payload = pagamento.to_dict()
        print(f"[DEBUG] POST {self.base_url}addItemPagamento payload={payload}")
        try:
            resp = self._post("addItemPagamento", payload)
        except requests.RequestException as ex:
            print(f"[DEBUG] addItemPagamento falhou ao conectar: {ex}")
            raise RuntimeError(f"Falha ao conectar em addItemPagamento: {ex}")

        print(f"[DEBUG] addItemPagamento status={resp.status_code} body={resp.text[:300]}")

        if resp.status_code >= 400:
            raise RuntimeError(
                f"addItemPagamento retornou HTTP {resp.status_code}. Detalhe: {resp.text[:300]}"
            )

    def get_lista_pagamentos(self, numero_pedido: int) -> List[Dict[str, Any]]:
        """Busca em tb_pedido_pagamento os pagamentos já persistidos para o pedido (GET /listaPagamentos)."""
        try:
            payload = self._getData(
                "listaPagamentos", filtroNumeroPedido(NUMERO_PEDIDO=int(numero_pedido or 0)).to_dict()
            )
        except Exception as ex:
            print(f"[DEBUG] listaPagamentos falhou: {ex}")
            return []

        if isinstance(payload, list):
            return [row for row in payload if isinstance(row, dict)]

        # Fallback: caso venha embrulhado como as demais listas do backend.
        return self._unwrap_products_payload(payload)

    def delete_item_pagamento(self, id_pagamento: int) -> None:
        """Remove um pagamento de tb_pedido_pagamento (POST /deleteItemPagamento)."""
        payload = filtroIDPagamento(ID_PAGAMENTO=int(id_pagamento or 0)).to_dict()
        print(f"[DEBUG] POST {self.base_url}deleteItemPagamento payload={payload}")
        try:
            resp = self._post("deleteItemPagamento", payload)
        except requests.RequestException as ex:
            print(f"[DEBUG] deleteItemPagamento falhou ao conectar: {ex}")
            raise RuntimeError(f"Falha ao conectar em deleteItemPagamento: {ex}")

        print(f"[DEBUG] deleteItemPagamento status={resp.status_code} body={resp.text[:300]}")

        if resp.status_code >= 400:
            raise RuntimeError(
                f"deleteItemPagamento retornou HTTP {resp.status_code}. Detalhe: {resp.text[:300]}"
            )

    def send_payment_data(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Envia dados de pagamento ao backend tentando endpoints conhecidos."""
        endpoints = [
            "postPagamentoMesa",
            "postPagamentoPedidoMesa",
            "postPagamentoPedido",
            "postRecebimentoMesa",
            "postBaixaPagamentoMesa",
        ]

        last_error: Optional[str] = None
        for endpoint in endpoints:
            try:
                resp = self._post(endpoint, payload)
                if resp.status_code in (404, 405):
                    continue
                resp.raise_for_status()
                return resp.json() if resp.content else {"ok": True, "endpoint": endpoint}
            except requests.HTTPError as ex:
                status = ex.response.status_code if ex.response is not None else None
                if status in (404, 405):
                    continue
                detail = ex.response.text if ex.response is not None else str(ex)
                raise RuntimeError(
                    f"Falha ao enviar pagamento em {endpoint}: HTTP {status} - {detail[:300]}"
                )
            except Exception as ex:
                last_error = f"{endpoint}: {str(ex)}"

        raise RuntimeError(
            "Nenhum endpoint de pagamento respondeu no backend. "
            f"Último erro: {last_error or 'sem detalhes'}"
        )

    def send_fechamento_mesa(self, fechamento: fechamentoMesa) -> Dict[str, Any]:
        """Envia fechamento da mesa (pedido + lista de pagamentos) ao backend."""
        payload = fechamento.to_dict()
        endpoints = [
            "gravaFechamentoMesa",
            "postFechamentoMesa",
            "postFechamentoPedidoMesa",
            "postFechamentoPedido",
            "fechaMesa",
            "fecharMesa",
            "postBaixaMesa",
        ]

        last_error: Optional[str] = None
        for endpoint in endpoints:
            try:
                resp = self._post(endpoint, payload)
                if resp.status_code in (404, 405):
                    continue
                resp.raise_for_status()
                return resp.json() if resp.content else {"ok": True, "endpoint": endpoint}
            except requests.HTTPError as ex:
                status = ex.response.status_code if ex.response is not None else None
                if status in (404, 405):
                    continue
                detail = ex.response.text if ex.response is not None else str(ex)
                raise RuntimeError(
                    f"Falha ao enviar fechamento em {endpoint}: HTTP {status} - {detail[:300]}"
                )
            except Exception as ex:
                last_error = f"{endpoint}: {str(ex)}"

        # Fallback de compatibilidade: envia cada pagamento individualmente.
        pagamentos = [p for p in payload.get("PAGAMENTOS", []) if isinstance(p, dict)]
        if not pagamentos:
            raise RuntimeError(
                "Nenhum endpoint de fechamento respondeu e não há pagamentos para fallback. "
                f"Último erro: {last_error or 'sem detalhes'}"
            )

        for idx, pagamento in enumerate(pagamentos, start=1):
            pagamento_payload = {
                "NUMERO_PEDIDO": int(payload.get("NUMERO_PEDIDO", 0) or 0),
                "NUMERO_MESA": int(payload.get("NUMERO_MESA", 0) or 0),
                "NOME_MESA": str(payload.get("NOME_MESA") or ""),
                "FORMA_PAGTO": str(pagamento.get("FORMA_PAGTO") or ""),
                "VALOR_PAGO": float(pagamento.get("VALOR_PAGO", 0) or 0),
                "NUMERO_PESSOAS": int(payload.get("NUMERO_PESSOAS", 1) or 1),
                "TAXA_SERVICO": float(payload.get("TAXA_SERVICO", 0) or 0),
                "TOTAL_PEDIDO": float(payload.get("TOTAL_PEDIDO", 0) or 0),
                "ORIGEM": str(pagamento.get("ORIGEM") or "Mesa"),
            }
            self.send_payment_data(pagamento_payload)

        return {
            "ok": True,
            "endpoint": "send_payment_data_fallback",
            "message": "Fechamento enviado por fallback de pagamentos",
            "attempted": len(pagamentos),
        }
