from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import services as s
from .deps import _wrap, get_db

router = APIRouter()


@router.post("/api/register", status_code=201)
def register(data: s.RegisterIn, db: Session = Depends(get_db)):
    u = _wrap(s.register, db, data)
    return {"id": u.id, "username": u.username}
