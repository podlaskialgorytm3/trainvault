"""Treningi (CRUD wraz z ćwiczeniami, seriami i szczegółami biegu)."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .. import models as m
from ..schemas import TrainingIn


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
        for s in e.sets:
            if ex.uses_weight and s.weight_kg is None:
                raise ValueError(f"Podaj ciężar (kg) dla ćwiczenia: {ex.name}")
        te.sets = [
            m.ExerciseSet(set_number=n, repetitions=s.repetitions,
                          weight_kg=s.weight_kg if ex.uses_weight else None)
            for n, s in enumerate(e.sets, 1)]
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
