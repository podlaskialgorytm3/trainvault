from datetime import date

from nicegui import ui

from .. import services as s
from ..db import SessionLocal
from .common import layout, uid


def summary(t: dict) -> str:
    if t["running"]:
        r = t["running"]
        parts = [f"{r['distance_km']:g} km", f"{r['pace']} min/km"]
        if r["average_heart_rate"]:
            parts.append(f"{r['average_heart_rate']} bpm")
        if r["run_description"]:
            parts.append(r["run_description"])
        return ", ".join(parts)
    return "; ".join(
        f"{e['name']}: " + ", ".join((f"{x['repetitions']}×{x['weight_kg']:g} kg" if x['weight_kg'] is not None
                    else f"{x['repetitions']} powt.") for x in e["sets"])
        for e in t["exercises"])


@ui.page("/")
def index_page():
    if not layout("Historia treningów"):
        return

    def load():
        with SessionLocal() as db:
            ts = s.list_trainings(
                db, uid(),
                date.fromisoformat(f.value) if f.value else None,
                date.fromisoformat(to.value) if to.value else None,
                typ.value if typ.value != "Wszystkie" else None)
            rows = []
            for t in ts:
                o = s.training_out(t)
                rows.append({"id": o["id"], "date": o["training_date"],
                             "type": o["training_type"], "details": summary(o), "notes": o["notes"] or ""})
        table.rows = rows
        table.update()

    def confirm_delete(tid):
        with ui.dialog() as d, ui.card():
            ui.label("Usunąć trening wraz ze wszystkimi powiązanymi danymi?")
            with ui.row():
                ui.button("Anuluj", on_click=d.close).props("flat")

                def go():
                    with SessionLocal() as db:
                        s.delete_training(db, uid(), tid)
                        db.commit()
                    d.close()
                    ui.notify("Usunięto trening")
                    load()
                ui.button("Usuń", on_click=go, color="negative")
        d.open()

    with ui.row().classes("items-end mx-4 gap-4"):
        f = ui.input("Od").props("type=date")
        to = ui.input("Do").props("type=date")
        typ = ui.select(["Wszystkie", s.RUN, s.STRENGTH], value="Wszystkie", label="Rodzaj").classes("w-40")
        ui.button("Filtruj", on_click=load)
        ui.button("Wyczyść", on_click=lambda: (f.set_value(""), to.set_value(""),
                                              typ.set_value("Wszystkie"), load())).props("outline")
        ui.button("Nowy trening", icon="add", on_click=lambda: ui.navigate.to("/training/new"))

    cols = [
        {"name": "date", "label": "Data", "field": "date", "sortable": True, "align": "left"},
        {"name": "type", "label": "Rodzaj", "field": "type", "sortable": True, "align": "left"},
        {"name": "details", "label": "Szczegóły", "field": "details", "align": "left",
         "style": "white-space: normal"},
        {"name": "notes", "label": "Notatki", "field": "notes", "align": "left"},
        {"name": "actions", "label": "", "field": "id"},
    ]
    table = ui.table(columns=cols, rows=[], row_key="id").classes("m-4")
    table.add_slot("body-cell-actions", """
        <q-td :props="props">
          <q-btn flat dense icon="edit" @click="$parent.$emit('edit', props.row)" />
          <q-btn flat dense color="negative" icon="delete" @click="$parent.$emit('del', props.row)" />
        </q-td>""")
    table.on("edit", lambda e: ui.navigate.to(f"/training/{e.args['id']}/edit"))
    table.on("del", lambda e: confirm_delete(e.args["id"]))
    load()
