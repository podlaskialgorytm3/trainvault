from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import services as s
from .deps import _wrap, current_user, get_db

router = APIRouter()


@router.get("/api/trainings")
def trainings(date_from: date | None = None, date_to: date | None = None,
              training_type: str | None = None, u=Depends(current_user), db: Session = Depends(get_db)):
    return [s.training_out(t) for t in s.list_trainings(db, u.id, date_from, date_to, training_type)]


@router.post("/api/trainings", status_code=201)
def create_training(data: s.TrainingIn, u=Depends(current_user), db: Session = Depends(get_db)):
    return s.training_out(_wrap(s.create_training, db, u.id, data))


@router.get("/api/trainings/{tid}")
def get_training(tid: int, u=Depends(current_user), db: Session = Depends(get_db)):
    return s.training_out(_wrap(s.get_training, db, u.id, tid))


@router.put("/api/trainings/{tid}")
def update_training(tid: int, data: s.TrainingIn, u=Depends(current_user), db: Session = Depends(get_db)):
    return s.training_out(_wrap(s.update_training, db, u.id, tid, data))


@router.delete("/api/trainings/{tid}", status_code=204)
def delete_training(tid: int, u=Depends(current_user), db: Session = Depends(get_db)):
    _wrap(s.delete_training, db, u.id, tid)
