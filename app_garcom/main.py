from __future__ import annotations

import sys

import flet as ft

from app import GarcomApp

MUTEX_NAME = "Global\\ZION_APP_GARCOM_MUTEX"

def ensure_single_instance() -> bool:
    try:
        import win32api
        import win32event
        import winerror
    except Exception:
        # Sem pywin32 ou ambiente não-Windows: não bloqueia execução.
        return True

    mutex = win32event.CreateMutex(None, False, MUTEX_NAME)
    if win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
        return False
    # Keep a reference alive for the process lifetime.
    globals()["_mutex"] = mutex
    return True

def main(page: ft.Page):
    try:
        page.window.maximized = True
    except Exception:
        try:
            page.window_maximized = True
        except Exception:
            pass

    GarcomApp(page)

if __name__ == "__main__":
    # Executa no navegador por padrão.
    app_kwargs = {
        "target": main,
        "assets_dir": "assets",
        "port": 9011,
    }

    web_view = getattr(ft, "WEB_BROWSER", None)
    if web_view is None and hasattr(ft, "AppView"):
        web_view = ft.AppView.WEB_BROWSER
    if web_view is not None:
        app_kwargs["view"] = web_view

    # Mutex de instância única só é útil no desktop local.
    if "view" not in app_kwargs:
        if not ensure_single_instance():
            print("O app do garçom já está em execução.")
            sys.exit(0)

    ft.app(**app_kwargs)
