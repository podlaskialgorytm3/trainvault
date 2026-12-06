from datetime import date

from pydantic import BaseModel, Field, field_validator, model_validator

from ..constants import PACE_RE, RUN, STRENGTH


class SetIn(BaseModel):
    repetitions: int = Field(gt=0, le=1000)
    weight_kg: float | None = Field(default=None, gt=0, le=1000)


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
