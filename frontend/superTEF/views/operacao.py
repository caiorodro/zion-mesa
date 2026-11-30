
import json
import os
import time

import flet as ft

from api.caixa import zionAPI

from base.utils import utils
from models.pagamentoAutorizado import pagamentoAutorizado

from superTEF.views.payment import payment_SuperTEF

from style.zControls import (
    zTextCell,
    zButtonDeleteFilaSuperTEF,
    zButtonRecebeFilaSuperTEF,
    zButtonDeletePagamento,
    zAlert_YesNo_SyncSuperTEF
)

class Operacao:
    def __init__(self, historicoCaixa: any):
        self.hs = historicoCaixa

    def carregaFilaSuperTEF(self):
        self.hs.showProcessingSuperTEF(True)

        self.hs.tableFilaSuperTEF.rows.clear()

        file = 'json_temp/pedidoListado.json'

        if not os.path.exists(file):
            self.hs.showProcessingSuperTEF(False)
            return

        content = None

        try:
            with open(file, "r", encoding="utf-8") as fi:
                content = fi.read()
        except Exception:
            pass

        if content is None:
            self.hs.showProcessingSuperTEF(False)
            return

        data = [pagamentoAutorizado(**item) for item in json.loads(content)]

        filtro = utils.onlyNumbers0(self.hs.txtNumeroPedidoST.value)

        if any(filtro):
            data = list(
                filter(lambda e: e.NUMERO_PEDIDO == int(filtro), data)
            )

        preRows = [
            ft.DataRow(
                cells=[
                    zTextCell(item.NUMERO_PEDIDO),
                    zTextCell(utils.toDateTimeFormatZion(item.DATA_PEDIDO)),
                    zTextCell(item.FORMA_PAGTO),
                    zTextCell(utils.currencyFormat(item.VALOR_PAGO)),
                    zTextCell(item.PAYMENT_UNIQUEID)
                ]
            )
            for item in data 
        ]

        [
            (
                row.cells.insert(
                    0, 
                    zButtonDeleteFilaSuperTEF(self.preRemoveFila, row, True)
                ),
                row.cells.append(
                    zButtonRecebeFilaSuperTEF(self.preRecebeFila, row)
                )
            )
            for row in preRows
        ]

        self.hs.tableFilaSuperTEF.rows = preRows

        try:
            self.hs.tableFilaSuperTEF.update()
        except:
            pass

        self.hs.showProcessingSuperTEF(False)
        
        try:
            self.hs.txtNumeroPedidoST.focus()
        except:
            pass

    def addPagamento_SuperTEF(self):

        value = list(
            filter(
                lambda e: e.key == self.comboPagamento_SuperTEF.value,
                self.comboPagamento_SuperTEF.options
            )
        )[0].text

        dRow = ft.DataRow(
            cells=[
                zTextCell(value, 200)
            ]
        )

        dRow.cells.append(zButtonDeletePagamento(self.removePagamento_SuperTEF, dRow))

        self.hs.table_SuperTEF_Formas_Pagamento.rows.append(dRow)
        self.hs.table_SuperTEF_Formas_Pagamento.update()

        self.hs.setSuperTEF()

    def preRecebeFila(self, row: ft.DataRow, showMessageOnError: bool):
        self.hs.showProcessingSuperTEF(True)
        self.recebeFila_SuperTEF(row, showMessageOnError)
        self.hs.showProcessingSuperTEF(False)

    def recebeTodosSuperTEF(self):

        def syncItem():
            self.hs.showProcessingSuperTEF(True)

            while any(self.hs.tableFilaSuperTEF.rows):
                self.recebeFila_SuperTEF(self.hs.tableFilaSuperTEF.rows[0], False)
                time.sleep(1)

            self.hs.showProcessingSuperTEF(False)

        confirm = zAlert_YesNo_SyncSuperTEF(
            'Sincronizar os pagamentos da maquininha?',
            self.hs.cx.page,
            syncItem
        )

        self.hs.cx.page.open(confirm)

    def rejeitaTodosSuperTEF(self):
        
        def syncItem():
            self.hs.showProcessingSuperTEF(True)

            while any(self.hs.tableFilaSuperTEF.rows):
                self.removeFila_SuperTEF(self.hs.tableFilaSuperTEF.rows[0], True)
                time.sleep(1)

            self.hs.showProcessingSuperTEF(False)

        confirm = zAlert_YesNo_SyncSuperTEF(
            'Limpar os pagamentos da maquininha?',
            self.hs.cx.page,
            syncItem
        )

        self.hs.cx.page.open(confirm)

    def removePagamento_SuperTEF(self, row: ft.DataRow):
        self.hs.table_SuperTEF_Formas_Pagamento.rows.remove(row)
        self.hs.table_SuperTEF_Formas_Pagamento.update()

        self.hs.setSuperTEF()

    def preRemoveFila(self, row: ft.DataRow, rejeitar: bool):
        self.hs.showProcessingSuperTEF(True)
        self.removeFila_SuperTEF(row, rejeitar)
        self.hs.showProcessingSuperTEF(False)

    def removeFila_SuperTEF(self, row: ft.DataRow, rejeitar: bool):
        if rejeitar:
            pag = payment_SuperTEF()

            try:
                pag.rejeitaPagamento(
                    payment_uniqueid=row.cells[5].content.content.value
                )
            except:
                pass
            finally:
                del pag

        file = 'json_temp/pedidoListado.json'

        with open(file, 'r', encoding='utf-8') as fi:
            content = fi.read()

        data = [pagamentoAutorizado(**item) for item in json.loads(content)]

        filtered = list(
            filter(
                lambda e: e.PAYMENT_UNIQUEID == row.cells[5].content.content.value,
                data
            )
        )[0]

        data.remove(filtered)

        with open(file, 'w', encoding='utf-8') as fi:
            fi.write(json.dumps([item.__dict__ for item in data]))

        self.hs.tableFilaSuperTEF.rows.remove(row)
        self.hs.tableFilaSuperTEF.update()

    def recebeFila_SuperTEF(self, row: ft.DataRow, showMessageOnError: bool):
        pag = payment_SuperTEF()

        result = None

        try:
            result = pag.getRespostaPagamento(
                payment_uniqueid=row.cells[5].content.content.value
            )
        except:
            pass
        finally:
            del pag

        if result.payment_data.authorization_date_time is None:
            if showMessageOnError:
                self.hs.cx.showAlert('Pagamento não recebido ainda')

            return

        self.gravaDados_PagamentoAutorizado(
            pagamentoAutorizado(
                NUMERO_PEDIDO=row.cells[1].content.content.value,
                DATA_PEDIDO=row.cells[2].content.content.value,
                FORMA_PAGTO=row.cells[3].content.content.value,
                VALOR_PAGO=result.payment_order.amount,
                DATA_AUTORIZACAO=result.payment_data.authorization_date_time,
                NSU=result.payment_data.nsu,
                BANDEIRA=result.payment_data.brand,
                PAYMENT_UNIQUEID=str(result.payment_uniqueid),
                ID_TERMINAL=result.payment_data.pos_id
            )
        )

        self.removeFila_SuperTEF(
            row=row,
            rejeitar=False
            )
        
    def gravaDados_PagamentoAutorizado(self, dados: pagamentoAutorizado):
        api = zionAPI()

        result = api.makeRequest(
            "post", 
            f"{api.url}gravaDados_PagamentoAutorizado", 
            dados.__dict__
        )

        if result is None:
            self.hs.cx.showAlert(
                f"Erro interno. Verifique se o servidor {api.url} está funcionando"
            )

        if result.status_code == 200:
            pass

        elif result.status_code not in [200]:
            self.hs.cx.showAlert(
                f"Erro interno. Entre em contato com o suporte da Zion\n{result.text}"
            )
