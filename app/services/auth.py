"""Użytkownicy: rejestracja i uwierzytelnianie."""
import hashlib
import hmac
import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..schemas import RegisterIn


def _hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return salt.hex() + "$" + h.hex()


def _verify(password: str, stored: str) -> bool:
    salt_hex, h = stored.split("$")
    return hmac.compare_digest(_hash(password, bytes.fromhex(salt_hex)).split("$")[1], h)


def register(db: Session, data: RegisterIn) -> m.User:
    if db.scalar(select(m.User).where(m.User.username == data.username)):
        raise ValueError("Użytkownik o takiej nazwie już istnieje")
    u = m.User(username=data.username, password_hash=_hash(data.password))
    db.add(u)
    db.flush()
    return u


def authenticate(db: Session, username: str, password: str) -> m.User | None:
    u = db.scalar(select(m.User).where(m.User.username == username))
    return u if u and _verify(password, u.password_hash) else None
