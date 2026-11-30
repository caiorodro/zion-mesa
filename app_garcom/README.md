# App Garcom - Atendimento de Mesa

## Requisitos
- Python 3.10.11
- Dependencias em requirements.txt

## Instalar
```bash
pip install -r requirements.txt
```

## Rodar
```bash
python main.py
```

## Fluxo implementado
- Carrega produtos/opcionais no startup e salva em JSON local (cache).
- Pesquisa local com split por espaco e busca por termos parciais.
- Exibe botoes dinamicos com os ultimos 15 itens pedidos.
- Lista de produtos com foto, descricao abreviada, preco e controle de quantidade.
- Dialogo de opcionais e observacao por item.
- Conferencia do pedido antes do envio.
- Envio para backend com preferencia por contrato completo `Pedido` e `itemPedido`.
- Fallback para endpoints legados (`abreNovaMesa`, `abreConsumoMesa`, `addItem`, `savePedido`).
- Ao concluir envio, reinicia atendimento pedindo nova mesa no proximo item.

## Observacoes
- Endpoint preferencial para cardapio/opcionais:
  - `GET /garcom/cardapio-digital`
  - `GET /garcom/produto-opcional`
- Endpoint preferencial de envio:
  - `POST /postPedidoGarcom`
- Se esses endpoints nao existirem, o app usa o fluxo legado do backend mesa em `http://127.0.0.1:2005/`.
