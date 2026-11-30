
import requests

from superTEF.models.paymentDetail import paymentDetail
from superTEF.models.paymentResponse import (
    Payment_Order, 
    Payment_Data, 
    payment_Response, 
    pedidoPagamento_SuperTEF
)

from superTEF.models.POSDetail import POSDetail, POSResponse

from superTEF.models.superTEF_Client import superTEF_Client

class payment_SuperTEF:
    def __init__(self):
        self.urlBase = 'https://api.supertef.com.br/api/'
        self.apiKey = __import__('os').getenv('SUPERTEF_API_KEY', '')

    def solicitaPagamento(self, pag: pedidoPagamento_SuperTEF, terminal: superTEF_Client) -> str:

        tabelaType = [
            (0, 'Todos'),
            (1, 'Debito'),
            (2, 'Credito'),
            (3, 'PIX'),
            (4, 'Voucher')
        ]

        typeId = list(
            filter(lambda e: pag.FORMA_PAGTO.lower() in e[1].lower(), tabelaType)
        )

        payload = paymentDetail(
            cliente_chave=terminal.cliente_chave,
            pos_id=terminal.pos_id,
            transaction_type=str(typeId[0][0]),
            installment_count=1,
            installment_type=1,
            amount=pag.VALOR_PAGO,
            order_id=str(pag.NUMERO_PEDIDO),
            description=f"Pag. Zion {pag.NUMERO_PEDIDO}",
            print_receipt=True
        ).__dict__

        headers = {
            'Authorization': f'Bearer {self.apiKey}',
            'Content-Type': 'application/json'
        }

        result = requests.post(
            url=f'{self.urlBase}pagamentos',
            json=payload, 
            headers=headers
            )

        data = result.json()

        paymentUniqueId = data['payment_uniqueid']

        return paymentUniqueId

    def getRespostaPagamento(self, payment_uniqueid: str) -> payment_Response:

        headers = {
            'Authorization': f'Bearer {self.apiKey}',
        }

        url = f'{self.urlBase}pagamentos/by-uniqueid/{payment_uniqueid}?payment_uniqueid=null'

        result = requests.get(
            url, 
            headers=headers
            )

        if result.status_code != 200:
            raise Exception(f'Erro ao consultar pagamento: {result.status_code} - {result.text.encode("utf-8")}')

        data = result.json()

        response = payment_Response(**data)
        response.payment_order = Payment_Order(**response.payment_order)
        response.payment_data = Payment_Data(**response.payment_data)

        return response

    def criarPOS(self, dadosPOS: POSDetail ) -> POSResponse:

        payload = dadosPOS.__dict__

        headers = {
            'Authorization': f'Bearer {self.apiKey}',
            'Content-Type': 'application/json'
        }

        result = requests.post(
            url = self.urlBase,
            headers=headers,
            json=payload
        )

        data = result.json()

        POS = POSResponse(**data)

        return POS

    def rejeitaPagamento(self, payment_uniqueid: str) -> bool:

        headers = {
            'Authorization': f'Bearer {self.apiKey}',
        }

        url = f'{self.urlBase}pagamentos/cancelar/{payment_uniqueid}'

        result = requests.put(
            url, 
            headers=headers
            )

        if result.status_code != 200:
            raise Exception(f'Erro ao rejeitar o pagamento: {result.status_code} - {result.text.encode("utf-8")}')

        data = result.json()

        return data['status']