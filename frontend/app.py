from datetime import datetime

import os
import ssl
import urllib.request

ssl._create_default_https_context = ssl._create_unverified_context

beer = '\U0001F37A'
drink = '\U0001F379'
skull = '\U0001F480'
burger = '\U0001F354'

def message(str1: str):
    print(f'{beer}{drink} [{datetime.strftime(datetime.now(), "%d/%m/%Y %H:%M")}] \033[92m{str1}\033[0m {burger}{beer}')

message('Aguarde! Iniciando o atendimento de Mesa da Zion...')

import flet as ft
from views.mesa import mesa

def main(page: ft.Page):

    page.title = "Zion PDV"
    
    icon_path = os.path.join(os.getcwd(), 'img\\mesa_atendimento.ico')

    if os.path.exists(icon_path):
        page.window.icon = icon_path

    page.title = 'Zion Mesas'
    page.vertical_alignment = ft.MainAxisAlignment.START
    page.window.maximized = True
    page.padding = 10
    page.theme_mode=ft.ThemeMode.DARK

    page.bgcolor = '#2E3349'

    dl = mesa(page)

    page.add(dl.content1)

    page.update()

    dl.startReading()

ft.app(
    target=main
)
