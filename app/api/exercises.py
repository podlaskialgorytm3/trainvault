from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import services as s
from .deps import _wrap, current_user, get_db

router = APIRouter()


@router.get("/api/exercises")
def exercises(u=Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": e.id, "name": e.name, "muscle_group": e.muscle_group, "uses_weight": e.uses_weight, "own": e.user_id is not None}
            for e in s.list_exercises(db, u.id)]


@router.post("/api/exercises", status_code=201)
def create_exercise(data: s.ExerciseIn, u=Depends(current_user), db: Session = Depends(get_db)):
    e = _wrap(s.create_exercise, db, u.id, data)
    return {"id": e.id, "name": e.name, "muscle_group": e.muscle_group, "uses_weight": e.uses_weight}


@router.put("/api/exercises/{eid}")
def update_exercise(eid: int, data: s.ExerciseIn, u=Depends(current_user), db: Session = Depends(get_db)):
    e = _wrap(s.update_exercise, db, u.id, eid, data)
    return {"id": e.id, "name": e.name, "muscle_group": e.muscle_group, "uses_weight": e.uses_weight}


@router.delete("/api/exercises/{eid}", status_code=204)
def delete_exercise(eid: int, u=Depends(current_user), db: Session = Depends(get_db)):
    _wrap(s.delete_exercise, db, u.id, eid)
