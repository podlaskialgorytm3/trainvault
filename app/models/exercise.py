from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.sql import true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base

if TYPE_CHECKING:
    from .training import Training


class Exercise(Base):
    __tablename__ = "exercise"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_exercise_user_name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    muscle_group: Mapped[str | None] = mapped_column(String(50))
    # False = ćwiczenie bez obciążenia (np. podciąganie) – serie bez kg
    uses_weight: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    # własne ćwiczenia użytkownika
    user_id: Mapped[int | None] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)


class TrainingExercise(Base):
    __tablename__ = "training_exercise"
    id: Mapped[int] = mapped_column(primary_key=True)
    training_id: Mapped[int] = mapped_column(ForeignKey("training.id", ondelete="CASCADE"), index=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercise.id", ondelete="RESTRICT"))
    order_no: Mapped[int] = mapped_column(Integer)

    training: Mapped[Training] = relationship(back_populates="exercises")
    exercise: Mapped[Exercise] = relationship()
    sets: Mapped[list["ExerciseSet"]] = relationship(
        back_populates="training_exercise", cascade="all, delete-orphan",
        passive_deletes=True, order_by="ExerciseSet.set_number",
    )


class ExerciseSet(Base):
    __tablename__ = "exercise_set"
    __table_args__ = (
        CheckConstraint("repetitions > 0", name="ck_set_reps_pos"),
        CheckConstraint("weight_kg IS NULL OR weight_kg > 0", name="ck_set_weight_pos"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    training_exercise_id: Mapped[int] = mapped_column(
        ForeignKey("training_exercise.id", ondelete="CASCADE"), index=True
    )
    set_number: Mapped[int] = mapped_column(Integer)
    repetitions: Mapped[int] = mapped_column(Integer)
    weight_kg: Mapped[float | None] = mapped_column(Numeric(6, 2))

    training_exercise: Mapped[TrainingExercise] = relationship(back_populates="sets")
