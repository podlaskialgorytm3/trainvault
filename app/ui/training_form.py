from datetime import date

from nicegui import ui
from pydantic import ValidationError

from .. import services as s
from ..db import SessionLocal
from .common import err_text, layout, uid


def training_form(tid: int | None):
    state = {"type": s.RUN, "date": date.today().isoformat(), "notes": "",
             "distance": None, "pace": "", "hr": None, "desc": "", "exercises": []}
    with SessionLocal() as db:
        ex_options = {e.id: e.name + (f" ({e.muscle_group})" if e.muscle_group else "")
                      for e in s.list_exercises(db, uid())}
        ex_weight = {e.id: e.uses_weight for e in s.list_exercises(db, uid())}
        if tid:
            try:
                t = s.training_out(s.get_training(db, uid(), tid))
            except LookupError:
                ui.notify("Nie znaleziono treningu", type="negative")
                ui.navigate.to("/")
                return
            state.update(type=t["training_type"], date=t["training_date"], notes=t["notes"] or "")
            if t["running"]:
                r = t["running"]
                state.update(distance=r["distance_km"], pace=r["pace"],
                             hr=r["average_heart_rate"], desc=r["run_description"] or "")
            state["exercises"] = [
                {"exercise_id": e["exercise_id"],
                 "sets": [{"reps": x["repetitions"], "weight": x["weight_kg"]} for x in e["sets"]]}
                for e in t["exercises"]]

    def save():
        try:
            if state["type"] == s.RUN:
                payload = s.TrainingIn(
                    training_type=s.RUN, training_date=state["date"], notes=state["notes"] or None,
                    running=dict(distance_km=state["distance"], pace=state["pace"],
                                 average_heart_rate=state["hr"], run_description=state["desc"] or None))
            else:
                payload = s.TrainingIn(
                    training_type=s.STRENGTH, training_date=state["date"], notes=state["notes"] or None,
                    exercises=[dict(exercise_id=e["exercise_id"],
                                    sets=[dict(repetitions=x["reps"], weight_kg=x["weight"]) for x in e["sets"]])
                               for e in state["exercises"]])
            with SessionLocal() as db:
                if tid:
                    s.update_training(db, uid(), tid, payload)
                else:
                    s.create_training(db, uid(), payload)
                db.commit()
        except (ValidationError, ValueError, LookupError) as e:
            ui.notify(err_text(e), type="negative", multi_line=True)
            return
        ui.notify("Zapisano", type="positive")
        ui.navigate.to("/")

    def pick_exercise(e, value):
        # wywoływane tylko przez użytkownika (wartość początkowa nie odpala on_change)
        if e["exercise_id"] != value:
            e["exercise_id"] = value
            body.refresh()

    @ui.refreshable
    def body():
        if state["type"] == s.RUN:
            with ui.column().classes("w-full"):
                ui.number("Dystans (km)", min=0, format="%.2f").bind_value(state, "distance")
                ui.input("Tempo (m:ss na km)", placeholder="5:30").bind_value(state, "pace")
                ui.number("Średnie tętno (bpm)", min=0, precision=0).bind_value(state, "hr")
                ui.input("Opis biegu (np. long run)").bind_value(state, "desc").classes("w-full")
        else:
            for i, e in enumerate(state["exercises"]):
                with ui.card().classes("w-full"):
                    with ui.row().classes("items-center w-full"):
                        ui.select(ex_options, label=f"Ćwiczenie {i + 1}", value=e["exercise_id"],
                                  on_change=lambda ev, e=e: pick_exercise(e, ev.value)).classes("w-72")
                        ui.button(icon="delete", color="negative",
                                  on_click=lambda i=i: (state["exercises"].pop(i), body.refresh())).props("flat")
                    for j, x in enumerate(e["sets"]):
                        with ui.row().classes("items-center"):
                            ui.label(f"Seria {j + 1}").classes("w-16")
                            ui.number("Powtórzenia", min=1, precision=0).bind_value(x, "reps").classes("w-32")
                            if ex_weight.get(e["exercise_id"], True):
                                ui.number("Ciężar (kg)", min=0, format="%.2f").bind_value(x, "weight").classes("w-32")
                            else:
                                x["weight"] = None
                            ui.button(icon="close", on_click=lambda e=e, j=j: (e["sets"].pop(j), body.refresh())).props("flat dense")
                    ui.button("Dodaj serię", icon="add",
                              on_click=lambda e=e: (e["sets"].append({"reps": None, "weight": None}), body.refresh())).props("flat")
            ui.button("Dodaj ćwiczenie", icon="add",
                      on_click=lambda: (state["exercises"].append(
                          {"exercise_id": None, "sets": [{"reps": None, "weight": None}]}), body.refresh()))

    with ui.column().classes("mx-4 w-full max-w-3xl"):
        ui.input("Data").props("type=date").bind_value(state, "date")
        ui.select([s.RUN, s.STRENGTH], label="Rodzaj treningu",
                  on_change=lambda _: body.refresh()).bind_value(state, "type").classes("w-48")
        body()
        ui.textarea("Notatki").bind_value(state, "notes").classes("w-full")
        with ui.row():
            ui.button("Zapisz", icon="save", on_click=save)
            ui.button("Anuluj", on_click=lambda: ui.navigate.to("/")).props("outline")


@ui.page("/training/new")
def new_page():
    if layout("Nowy trening"):
        training_form(None)


@ui.page("/training/{tid}/edit")
def edit_page(tid: int):
    if layout("Edycja treningu"):
        training_form(tid)
