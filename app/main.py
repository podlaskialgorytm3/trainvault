"""REST API (FastAPI, HTTP Basic) + interfejs NiceGUI w jednym procesie."""

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from nicegui import ui
from pydantic import ValidationError
from sqlalchemy.orm import Session

from . import services as s
from .db import SECRET_KEY, SessionLocal

api = FastAPI(title="TrainVault API")
basic = HTTPBasic()


def get_db():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def current_user(cred: HTTPBasicCredentials = Depends(basic), db: Session = Depends(get_db)):
    u = s.authenticate(db, cred.username, cred.password)
    if not u:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Błędne dane logowania",
                            headers={"WWW-Authenticate": "Basic"})
    return u


def _wrap(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except LookupError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))


@api.post("/api/register", status_code=201)
def register(data: s.RegisterIn, db: Session = Depends(get_db)):
    u = _wrap(s.register, db, data)
    return {"id": u.id, "username": u.username}


@api.get("/api/trainings")
def trainings(date_from: s.date | None = None, date_to: s.date | None = None,
              training_type: str | None = None, u=Depends(current_user), db: Session = Depends(get_db)):
    return [s.training_out(t) for t in s.list_trainings(db, u.id, date_from, date_to, training_type)]


@api.post("/api/trainings", status_code=201)
def create_training(data: s.TrainingIn, u=Depends(current_user), db: Session = Depends(get_db)):
    return s.training_out(_wrap(s.create_training, db, u.id, data))


@api.get("/api/trainings/{tid}")
def get_training(tid: int, u=Depends(current_user), db: Session = Depends(get_db)):
    return s.training_out(_wrap(s.get_training, db, u.id, tid))


@api.put("/api/trainings/{tid}")
def update_training(tid: int, data: s.TrainingIn, u=Depends(current_user), db: Session = Depends(get_db)):
    return s.training_out(_wrap(s.update_training, db, u.id, tid, data))


@api.delete("/api/trainings/{tid}", status_code=204)
def delete_training(tid: int, u=Depends(current_user), db: Session = Depends(get_db)):
    _wrap(s.delete_training, db, u.id, tid)


@api.get("/api/exercises")
def exercises(u=Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": e.id, "name": e.name, "muscle_group": e.muscle_group, "own": e.user_id is not None}
            for e in s.list_exercises(db, u.id)]


@api.post("/api/exercises", status_code=201)
def create_exercise(data: s.ExerciseIn, u=Depends(current_user), db: Session = Depends(get_db)):
    e = _wrap(s.create_exercise, db, u.id, data)
    return {"id": e.id, "name": e.name, "muscle_group": e.muscle_group}


@api.put("/api/exercises/{eid}")
def update_exercise(eid: int, data: s.ExerciseIn, u=Depends(current_user), db: Session = Depends(get_db)):
    e = _wrap(s.update_exercise, db, u.id, eid, data)
    return {"id": e.id, "name": e.name, "muscle_group": e.muscle_group}


@api.delete("/api/exercises/{eid}", status_code=204)
def delete_exercise(eid: int, u=Depends(current_user), db: Session = Depends(get_db)):
    _wrap(s.delete_exercise, db, u.id, eid)


# ====================== UI (NiceGUI) ======================
from nicegui import app as ngapp  # noqa: E402
from datetime import date  # noqa: E402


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
        ui.label("TrainVault").classes("text-2xl font-bold")
        user = ui.input("Login").classes("w-full")
        pw = ui.input("Hasło", password=True, password_toggle_button=True).classes("w-full")
        pw.on("keydown.enter", do_login)
        with ui.row():
            ui.button("Zaloguj", on_click=do_login)
            ui.button("Zarejestruj", on_click=do_register).props("outline")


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
        f"{e['name']}: " + ", ".join(f"{x['repetitions']}×{x['weight_kg']:g} kg" for x in e["sets"])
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


def training_form(tid: int | None):
    state = {"type": s.RUN, "date": date.today().isoformat(), "notes": "",
             "distance": None, "pace": "", "hr": None, "desc": "", "exercises": []}
    with SessionLocal() as db:
        ex_options = {e.id: e.name + (f" ({e.muscle_group})" if e.muscle_group else "")
                      for e in s.list_exercises(db, uid())}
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
                        ui.select(ex_options, label=f"Ćwiczenie {i + 1}").bind_value(e, "exercise_id").classes("w-72")
                        ui.button(icon="delete", color="negative",
                                  on_click=lambda i=i: (state["exercises"].pop(i), body.refresh())).props("flat")
                    for j, x in enumerate(e["sets"]):
                        with ui.row().classes("items-center"):
                            ui.label(f"Seria {j + 1}").classes("w-16")
                            ui.number("Powtórzenia", min=1, precision=0).bind_value(x, "reps").classes("w-32")
                            ui.number("Ciężar (kg)", min=0, format="%.2f").bind_value(x, "weight").classes("w-32")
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


@ui.page("/exercises")
def exercises_page():
    if not layout("Moje ćwiczenia siłowe"):
        return

    def load():
        with SessionLocal() as db:
            rows = [{"id": e.id, "name": e.name, "muscle_group": e.muscle_group or ""}
                    for e in s.list_exercises(db, uid()) if e.user_id == uid()]
        table.rows = rows
        table.update()

    def add():
        try:
            data = s.ExerciseIn(name=name.value.strip(), muscle_group=group.value.strip() or None)
            with SessionLocal() as db:
                s.create_exercise(db, uid(), data)
                db.commit()
        except (ValidationError, ValueError) as e:
            ui.notify(err_text(e), type="negative")
            return
        name.set_value("")
        group.set_value("")
        load()

    def edit(row):
        with ui.dialog() as d, ui.card():
            n = ui.input("Nazwa", value=row["name"])
            g = ui.input("Partia mięśniowa", value=row["muscle_group"])

            def go():
                try:
                    data = s.ExerciseIn(name=n.value.strip(), muscle_group=g.value.strip() or None)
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
        ui.button("Dodaj", icon="add", on_click=add)
    cols = [{"name": "name", "label": "Nazwa", "field": "name", "align": "left"},
            {"name": "muscle_group", "label": "Partia", "field": "muscle_group", "align": "left"},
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


ui.run_with(api, storage_secret=SECRET_KEY, title="TrainVault")
app = api
