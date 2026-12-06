from nicegui import app as ngapp
from nicegui import ui
from pydantic import ValidationError


def uid():
    return ngapp.storage.user.get("uid")


def layout(title: str):
    if not uid():
        ui.navigate.to("/login")
        return False
    with ui.header().classes("items-center justify-between"):
        ui.label("TrainVault – dziennik treningów").classes("text-xl font-bold")
        with ui.row().classes("items-center"):
            ui.button("Treningi", on_click=lambda: ui.navigate.to("/")).props("flat color=white")
            ui.button("Ćwiczenia", on_click=lambda: ui.navigate.to("/exercises")).props("flat color=white")
            ui.label(ngapp.storage.user.get("username", "")).classes("opacity-80")
            ui.button(icon="logout", on_click=logout).props("flat color=white")
    ui.label(title).classes("text-2xl m-4")
    return True


def logout():
    ngapp.storage.user.clear()
    ui.navigate.to("/login")


def err_text(e: Exception) -> str:
    if isinstance(e, ValidationError):
        return "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())
    return str(e)
