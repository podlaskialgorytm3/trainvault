"""Katalog ćwiczeń (CRUD)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..schemas import ExerciseIn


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
    if ex.uses_weight != data.uses_weight and db.scalar(
            select(m.TrainingExercise.id).where(m.TrainingExercise.exercise_id == ex_id).limit(1)):
        raise ValueError("Nie można zmienić obciążenia ćwiczenia użytego w treningach")
    ex.name, ex.muscle_group, ex.uses_weight = data.name, data.muscle_group, data.uses_weight
    db.flush()
    return ex


def delete_exercise(db: Session, user_id: int, ex_id: int) -> None:
    ex = _own_exercise(db, ex_id, user_id)
    used = db.scalar(select(m.TrainingExercise.id).where(m.TrainingExercise.exercise_id == ex_id).limit(1))
    if used:
        raise ValueError("Ćwiczenie jest używane w treningach – usuń je najpierw z treningów")
    db.delete(ex)
