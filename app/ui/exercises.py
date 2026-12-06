from nicegui import ui
from pydantic import ValidationError

from .. import services as s
from ..db import SessionLocal
from .common import err_text, layout, uid


@ui.page("/exercises")
def exercises_page():
    if not layout("Moje ćwiczenia siłowe"):
        return

    def load():
        with SessionLocal() as db:
            rows = [{"id": e.id, "name": e.name, "muscle_group": e.muscle_group or "",
                     "weight": "tak" if e.uses_weight else "nie", "uses_weight": e.uses_weight}
                    for e in s.list_exercises(db, uid()) if e.user_id == uid()]
        table.rows = rows
        table.update()

    def add():
        try:
            data = s.ExerciseIn(name=name.value.strip(), muscle_group=group.value.strip() or None,
                                uses_weight=uw.value)
            with SessionLocal() as db:
                s.create_exercise(db, uid(), data)
                db.commit()
        except (ValidationError, ValueError) as e:
            ui.notify(err_text(e), type="negative")
            return
        name.set_value("")
        uw.set_value(True)
        group.set_value("")
        load()

    def edit(row):
        with ui.dialog() as d, ui.card():
            n = ui.input("Nazwa", value=row["name"])
            g = ui.input("Partia mięśniowa", value=row["muscle_group"])
            u = ui.checkbox("Z obciążeniem (kg)", value=row["uses_weight"])

            def go():
                try:
                    data = s.ExerciseIn(name=n.value.strip(), muscle_group=g.value.strip() or None,
                                    uses_weight=u.value)
                    with SessionLocal() as db:
                        s.update_exercise(db, uid(), row["id"], data)
                        db.commit()
                except Exception as e:
                    ui.notify(err_text(e), type="negative")
                    return
                d.close()
                load()
            with ui.row():
                ui.button("Anuluj", on_click=d.close).props("flat")
                ui.button("Zapisz", on_click=go)
        d.open()

    def delete(row):
        try:
            with SessionLocal() as db:
                s.delete_exercise(db, uid(), row["id"])
                db.commit()
        except Exception as e:
            ui.notify(err_text(e), type="negative")
            return
        load()

    with ui.row().classes("items-end mx-4 gap-4"):
        name = ui.input("Nazwa ćwiczenia")
        group = ui.input("Partia mięśniowa")
        uw = ui.checkbox("Z obciążeniem (kg)", value=True)
        ui.button("Dodaj", icon="add", on_click=add)
    cols = [{"name": "name", "label": "Nazwa", "field": "name", "align": "left"},
            {"name": "muscle_group", "label": "Partia", "field": "muscle_group", "align": "left"},
            {"name": "weight", "label": "Z kg", "field": "weight", "align": "left"},
            {"name": "actions", "label": "", "field": "id"}]
    table = ui.table(columns=cols, rows=[], row_key="id").classes("m-4 w-full max-w-2xl")
    table.add_slot("body-cell-actions", """
        <q-td :props="props">
          <q-btn flat dense icon="edit" @click="$parent.$emit('edit', props.row)" />
          <q-btn flat dense color="negative" icon="delete" @click="$parent.$emit('del', props.row)" />
        </q-td>""")
    table.on("edit", lambda e: edit(e.args))
    table.on("del", lambda e: delete(e.args))
    load()
