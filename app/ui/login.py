from nicegui import app as ngapp
from nicegui import ui
from pydantic import ValidationError

from .. import services as s
from ..db import SessionLocal
from .common import err_text


@ui.page("/login")
def login_page():
    def do_login():
        with SessionLocal() as db:
            u = s.authenticate(db, user.value, pw.value)
        if not u:
            ui.notify("Błędny login lub hasło", type="negative")
            return
        ngapp.storage.user.update(uid=u.id, username=u.username)
        ui.navigate.to("/")

    def do_register():
        try:
            data = s.RegisterIn(username=user.value, password=pw.value)
            with SessionLocal() as db:
                u = s.register(db, data)
                db.commit()
            ngapp.storage.user.update(uid=u.id, username=u.username)
            ui.navigate.to("/")
        except (ValidationError, ValueError) as e:
            ui.notify(err_text(e), type="negative")

    with ui.card().classes("absolute-center w-96"):
        ui.label("Dziennik treningów").classes("text-2xl font-bold")
        user = ui.input("Login").classes("w-full")
        pw = ui.input("Hasło", password=True, password_toggle_button=True).classes("w-full")
        pw.on("keydown.enter", do_login)
        with ui.row():
            ui.button("Zaloguj", on_click=do_login)
            ui.button("Zarejestruj", on_click=do_register).props("outline")
