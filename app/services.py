"""Schematy Pydantic (walidacja) i warstwa serwisowa (CRUD)."""
import hashlib
import hmac
import os
import re
from datetime import date

from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from . import models as m

RUN = "Bieg"
STRENGTH = "Siłowy"
PACE_RE = re.compile(r"^\d{1,2}:[0-5]\d$")


# ---------- walidacja ----------
class SetIn(BaseModel):
    repetitions: int = Field(gt=0, le=1000)
    weight_kg: float = Field(gt=0, le=1000)


class ExerciseEntryIn(BaseModel):
    exercise_id: int
    sets: list[SetIn] = Field(min_length=1)


class RunningIn(BaseModel):
    distance_km: float = Field(gt=0, le=1000)
    pace: str
    average_heart_rate: int | None = Field(default=None, ge=30, le=250)
    run_description: str | None = Field(default=None, max_length=255)

    @field_validator("pace")
    @classmethod
    def _pace(cls, v: str) -> str:
        v = v.strip()
        if not PACE_RE.match(v):
            raise ValueError("tempo w formacie m:ss, np. 5:30")
        return v


class TrainingIn(BaseModel):
    training_type: str  # "Bieg" | "Siłowy"
    training_date: date
    notes: str | None = None
    running: RunningIn | None = None
    exercises: list[ExerciseEntryIn] = []

    @model_validator(mode="after")
    def _consistency(self):
        if self.training_type == RUN:
            if self.running is None:
                raise ValueError("trening biegowy wymaga danych biegu")
            if self.exercises:
                raise ValueError("trening biegowy nie ma ćwiczeń")
        elif self.training_type == STRENGTH:
            if not self.exercises:
                raise ValueError("trening siłowy wymaga co najmniej jednego ćwiczenia")
            if self.running:
                raise ValueError("trening siłowy nie ma danych biegu")
        else:
            raise ValueError("nieznany rodzaj treningu")
        return self


class ExerciseIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    muscle_group: str | None = Field(default=None, max_length=50)


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=128)


# ---------- użytkownicy ----------
def _hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return salt.hex() + "$" + h.hex()


def _verify(password: str, stored: str) -> bool:
    salt_hex, h = stored.split("$")
    return hmac.compare_digest(_hash(password, bytes.fromhex(salt_hex)).split("$")[1], h)


def register(db: Session, data: RegisterIn) -> m.User:
    if db.scalar(select(m.User).where(m.User.username == data.username)):
        raise ValueError("Użytkownik o takiej nazwie już istnieje")
    u = m.User(username=data.username, password_hash=_hash(data.password))
    db.add(u)
    db.flush()
    return u


def authenticate(db: Session, username: str, password: str) -> m.User | None:
    u = db.scalar(select(m.User).where(m.User.username == username))
    return u if u and _verify(password, u.password_hash) else None


# ---------- ćwiczenia ----------
def list_exercises(db: Session, user_id: int) -> list[m.Exercise]:
    q = select(m.Exercise).where((m.Exercise.user_id == user_id) | (m.Exercise.user_id.is_(None)))
    return list(db.scalars(q.order_by(m.Exercise.name)))


def _own_exercise(db: Session, ex_id: int, user_id: int) -> m.Exercise:
    ex = db.get(m.Exercise, ex_id)
    if not ex or ex.user_id != user_id:
        raise LookupError("Nie znaleziono ćwiczenia")
    return ex


def create_exercise(db: Session, user_id: int, data: ExerciseIn) -> m.Exercise:
    dup = db.scalar(select(m.Exercise).where(m.Exercise.user_id == user_id, m.Exercise.name == data.name))
    if dup:
        raise ValueError("Takie ćwiczenie już istnieje")
    ex = m.Exercise(user_id=user_id, **data.model_dump())
    db.add(ex)
    db.flush()
    return ex


def update_exercise(db: Session, user_id: int, ex_id: int, data: ExerciseIn) -> m.Exercise:
    ex = _own_exercise(db, ex_id, user_id)
    ex.name, ex.muscle_group = data.name, data.muscle_group
    db.flush()
    return ex


def delete_exercise(db: Session, user_id: int, ex_id: int) -> None:
    ex = _own_exercise(db, ex_id, user_id)
    used = db.scalar(select(m.TrainingExercise.id).where(m.TrainingExercise.exercise_id == ex_id).limit(1))
    if used:
        raise ValueError("Ćwiczenie jest używane w treningach – usuń je najpierw z treningów")
    db.delete(ex)


# ---------- treningi ----------
def _type_id(db: Session, name: str) -> int:
    return db.scalar(select(m.TrainingType.id).where(m.TrainingType.name == name))


def _fill_children(db: Session, t: m.Training, data: TrainingIn, user_id: int) -> None:
    if data.running:
        t.running = m.RunningDetails(**data.running.model_dump())
    for i, e in enumerate(data.exercises, 1):
        ex = db.get(m.Exercise, e.exercise_id)
        if not ex or ex.user_id not in (None, user_id):
            raise ValueError("Nieprawidłowe ćwiczenie")
        te = m.TrainingExercise(exercise_id=e.exercise_id, order_no=i)
        te.sets = [m.ExerciseSet(set_number=n, **s.model_dump()) for n, s in enumerate(e.sets, 1)]
        t.exercises.append(te)


def _load():
    return (
        selectinload(m.Training.training_type),
        selectinload(m.Training.running),
        selectinload(m.Training.exercises).selectinload(m.TrainingExercise.exercise),
        selectinload(m.Training.exercises).selectinload(m.TrainingExercise.sets),
    )


def create_training(db: Session, user_id: int, data: TrainingIn) -> m.Training:
    t = m.Training(user_id=user_id, training_type_id=_type_id(db, data.training_type),
                   training_date=data.training_date, notes=data.notes)
    _fill_children(db, t, data, user_id)
    db.add(t)
    db.flush()
    return get_training(db, user_id, t.id)


def get_training(db: Session, user_id: int, tid: int) -> m.Training:
    t = db.scalar(select(m.Training).options(*_load()).where(m.Training.id == tid, m.Training.user_id == user_id))
    if not t:
        raise LookupError("Nie znaleziono treningu")
    return t


def update_training(db: Session, user_id: int, tid: int, data: TrainingIn) -> m.Training:
    t = get_training(db, user_id, tid)
    t.training_type_id = _type_id(db, data.training_type)
    t.training_date, t.notes = data.training_date, data.notes
    t.running = None
    t.exercises.clear()
    db.flush()  # usuwa stare powiązane rekordy (orphan)
    _fill_children(db, t, data, user_id)
    db.flush()
    return get_training(db, user_id, tid)


def delete_training(db: Session, user_id: int, tid: int) -> None:
    db.delete(get_training(db, user_id, tid))  # kaskadowo: running, ćwiczenia, serie


def list_trainings(db: Session, user_id: int, date_from: date | None = None,
                   date_to: date | None = None, training_type: str | None = None) -> list[m.Training]:
    q = select(m.Training).options(*_load()).where(m.Training.user_id == user_id)
    if date_from:
        q = q.where(m.Training.training_date >= date_from)
    if date_to:
        q = q.where(m.Training.training_date <= date_to)
    if training_type:
        q = q.join(m.TrainingType).where(m.TrainingType.name == training_type)
    return list(db.scalars(q.order_by(m.Training.training_date.desc(), m.Training.id.desc())))


# ---------- serializacja ----------
def training_out(t: m.Training) -> dict:
    return {
        "id": t.id, "training_type": t.training_type.name,
        "training_date": t.training_date.isoformat(), "notes": t.notes,
        "running": None if not t.running else {
            "distance_km": float(t.running.distance_km), "pace": t.running.pace,
            "average_heart_rate": t.running.average_heart_rate,
            "run_description": t.running.run_description},
        "exercises": [{
            "id": te.id, "exercise_id": te.exercise_id, "name": te.exercise.name, "order_no": te.order_no,
            "sets": [{"set_number": s.set_number, "repetitions": s.repetitions,
                      "weight_kg": float(s.weight_kg)} for s in te.sets]} for te in t.exercises],
    }
