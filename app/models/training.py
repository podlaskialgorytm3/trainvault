from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base

if TYPE_CHECKING:
    from .exercise import TrainingExercise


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
