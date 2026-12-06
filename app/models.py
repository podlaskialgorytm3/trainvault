"""Model bazy danych zgodny z propozycją projektu (6 tabel merytorycznych)
+ tabela User (logowanie) powiązana z Training i Exercise."""
from datetime import date

from sqlalchemy import (CheckConstraint, Date, ForeignKey, Integer, Numeric,
                        String, Text, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class User(Base):
    __tablename__ = "user"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))


class TrainingType(Base):
    __tablename__ = "training_type"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    trainings: Mapped[list["Training"]] = relationship(back_populates="training_type")


class Training(Base):
    __tablename__ = "training"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    training_type_id: Mapped[int] = mapped_column(ForeignKey("training_type.id"))
    training_date: Mapped[date] = mapped_column(Date, index=True)
    notes: Mapped[str | None] = mapped_column(Text)

    training_type: Mapped[TrainingType] = relationship(back_populates="trainings")
    running: Mapped["RunningDetails | None"] = relationship(
        back_populates="training", uselist=False, cascade="all, delete-orphan", passive_deletes=True
    )
    exercises: Mapped[list["TrainingExercise"]] = relationship(
        back_populates="training", cascade="all, delete-orphan",
        passive_deletes=True, order_by="TrainingExercise.order_no",
    )


class RunningDetails(Base):
    __tablename__ = "running_details"
    __table_args__ = (
        CheckConstraint("distance_km > 0", name="ck_run_distance_pos"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    training_id: Mapped[int] = mapped_column(
        ForeignKey("training.id", ondelete="CASCADE"), unique=True
    )  # unique => relacja 1 : 0..1
    distance_km: Mapped[float] = mapped_column(Numeric(6, 2))
    pace: Mapped[str] = mapped_column(String(10))  # format m:ss (min/km)
    average_heart_rate: Mapped[int | None] = mapped_column(Integer)
    run_description: Mapped[str | None] = mapped_column(String(255))

    training: Mapped[Training] = relationship(back_populates="running")


class Exercise(Base):
    __tablename__ = "exercise"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_exercise_user_name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    muscle_group: Mapped[str | None] = mapped_column(String(50))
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
        CheckConstraint("weight_kg > 0", name="ck_set_weight_pos"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    training_exercise_id: Mapped[int] = mapped_column(
        ForeignKey("training_exercise.id", ondelete="CASCADE"), index=True
    )
    set_number: Mapped[int] = mapped_column(Integer)
    repetitions: Mapped[int] = mapped_column(Integer)
    weight_kg: Mapped[float] = mapped_column(Numeric(6, 2))

    training_exercise: Mapped[TrainingExercise] = relationship(back_populates="sets")
