# import flet as ft

# def main(page: ft.Page):
#     page.title = "Containers - clickable and not"
#     page.vertical_alignment = ft.MainAxisAlignment.CENTER
#     page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

#     page.add(
#         ft.Row(
#             [
#                 ft.Container(
#                     content=ft.Text("Non clickable"),
#                     margin=10,
#                     padding=10,
#                     alignment=ft.alignment.center,
#                     bgcolor=ft.Colors.AMBER,
#                     width=150,
#                     height=150,
#                     border_radius=10,
#                 ),
#             ],
#             alignment=ft.MainAxisAlignment.CENTER,
#         ),
#     )

# ft.app(main)

from typing import List

lista1 = [[1, 2, 3, 4, 5]]

def preencheFileiras(start: int) -> List:
    retorno = [start + i for i in range(0, 5)]
    return retorno

for i in range(2, 11):
    rec = lista1[-1][-1]
    lista1.append(preencheFileiras(rec + 1))

print(lista1)
