from dataclasses import dataclass
from typing import Optional

@dataclass
class Payment_Order:
    pos_id: int
    installment_type: int
    transaction_type: int
    installment_count: int
    amount: float
    order_id: str
    description: str
    print_receipt: bool
    enable_print: bool

@dataclass
class Payment_Data:
    pos_id: int
    id_payment: Optional[str] = None
    cardholder_name: Optional[str] = None
    brand: Optional[str] = None
    nsu: Optional[str] = None
    authorization_code: Optional[str] = None
    authorization_date_time: Optional[str] = None
    acquirer_banco: Optional[str] = None
    acquirer_cnpj: Optional[str] = None

@dataclass
class Cancel_Data:
    cancel_nsu: Optional[str] = None
    cancel_datetime: Optional[str] = None

@dataclass
class payment_Response:
    payment_uniqueid: int
    data_criacao: str
    created_at: str
    payment_status: int
    payment_message: str
    payment_order: Payment_Order
    payment_data: Payment_Data
    cancel_data: Optional[Cancel_Data] = None

@dataclass
class pedidoPagamento_SuperTEF:
    NUMERO_PEDIDO: int
    FORMA_PAGTO: str
    VALOR_PAGO: float