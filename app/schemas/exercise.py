from pydantic import BaseModel, Field


class ExerciseIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    muscle_group: str | None = Field(default=None, max_length=50)
    uses_weight: bool = True
