from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy.orm import Session

from .. import services as s
from ..db import SessionLocal

basic = HTTPBasic()


def get_db():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def current_user(cred: HTTPBasicCredentials = Depends(basic), db: Session = Depends(get_db)):
    u = s.authenticate(db, cred.username, cred.password)
    if not u:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Błędne dane logowania",
                            headers={"WWW-Authenticate": "Basic"})
    return u


def _wrap(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except LookupError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
