from dataclasses import dataclass
from typing import Optional

@dataclass
class paymentDetail:
   cliente_chave: str
   transaction_type: str
   installment_count: int
   installment_type: int
   amount: int
   order_id: str
   description: str
   print_receipt: bool
   pos_id: Optional[int] = None

#transaction_type: 0 Todos - 1 Debito - 2 Credito - 3 Pix - 4 Voucher