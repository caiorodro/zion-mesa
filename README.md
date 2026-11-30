# Zion Mesa

Sistema de **atendimento de mesas** para bares, adegas e restaurantes: abertura e consumo de mesas, comanda do garçom, fechamento de conta com taxa de serviço, pagamento por TEF, emissão de **NFC-e** e controle de caixa (abertura, sangria, reforço e fechamento).

Faz parte do ecossistema **Zion PDV**, usado em produção por estabelecimentos no Brasil, e compartilha o banco MySQL com o PDV, o Delivery e o back-office.

## Módulos

| Pasta | O que é | Stack |
|---|---|---|
| [`backend/`](backend/) | Microsserviço REST com cerca de 80 endpoints: mesas, pedidos, itens, pagamentos, caixa, clientes, produtos e NFC-e | FastAPI, Uvicorn, mysql-connector, PyJWT |
| [`frontend/`](frontend/) | Aplicativo de caixa e salão (desktop Windows): mapa de mesas, consumo, pagamento, NFC-e e impressão térmica | Flet 0.26, pythonnet + Zeus DFe (.NET), BrazilFiscalReport, pywin32 |
| [`app_garcom/`](app_garcom/) | App do garçom: cardápio em cache local, busca por termos parciais, opcionais/observações e envio do pedido para a mesa | Flet |

## Destaques técnicos

- **Arquitetura em camadas** no backend: `routes/` → `views/` (regras de negócio) → `infra/repositories/` (SQL parametrizado) → `infra/db.py` (pool de conexões).
- **NFC-e (modelo 65)** emitida a partir do Python, chamando a biblioteca .NET *Zeus DFe* via `pythonnet`: assinatura, transmissão à SEFAZ, contingência e fila de atualização.
- **TEF integrado** (SuperTEF) para crédito, débito e PIX direto do fechamento da mesa.
- **Impressão térmica** de pré-conta, comanda de cozinha, sangria e fechamento de caixa (ESC/POS).
- **Interface "lite"** (`frontend/appLite.py`), uma versão nova do caixa com tema claro/escuro que reutiliza os mesmos endpoints da interface original.
- Empacotamento em executável Windows com **PyInstaller**, e deploy do backend em Linux (systemd + nginx).

## Como rodar (desenvolvimento)

Requer Python 3.10 e um MySQL com o schema do Zion PDV.

```bash
# backend
cd backend
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
set DB_USER=root
set DB_PASSWORD=sua_senha
set SECRET_KEY=um_segredo_aleatorio
python main.py            # http://127.0.0.1:2005  (/docs = Swagger)

# frontend (caixa / salão)
cd ../frontend
pip install -r requirements.txt
python appLite.py
```

Configurações locais ficam em `frontend/cfg/` (`prefServer.json`, `superTEF.json`, `prefs.json`) e `frontend/Zeus/` (certificado A1, CSC e dados do emitente da NFC-e). Os arquivos versionados trazem só valores de exemplo.

> As DLLs da biblioteca Zeus DFe e o emulador SuperTEF não estão no repositório. Obtenha-os nos projetos de origem e coloque-os em `frontend/Zeus/lib/` e `superTEF/emulador/`.

## Como foi construído

Projeto desenvolvido por um Forward Deployed Engineer: requisitos levantados direto na operação dos clientes e software entregue em produção. A engenharia usa IA de forma intensiva, com **Claude / Claude Code** como par de programação em arquitetura, implementação, revisão, migrações e scripts de deploy.

## Autor

**Caio Rodrigues**, Forward Deployed Engineer · Python · IA aplicada

Disponível para **projetos freelance**: sistemas sob medida, integrações fiscais (NFC-e/NFS-e), pagamentos e automação com IA.
[GitHub](https://github.com/caiorodro) · [LinkedIn](https://www.linkedin.com/in/caio-rodrigues-300a8414/)
