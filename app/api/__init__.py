from fastapi import FastAPI

from . import auth, exercises, trainings

api = FastAPI(title="Dziennik treningów API", version="1.0.0")
for _m in (auth, trainings, exercises):
    api.include_router(_m.router)
