from fastapi import FastAPI

from . import auth, exercises, trainings

api = FastAPI(title="TrainVault API")
for _m in (auth, trainings, exercises):
    api.include_router(_m.router)
