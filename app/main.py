"""Punkt wejścia: REST API (FastAPI) + interfejs NiceGUI w jednym procesie."""
from nicegui import ui

from . import ui as _pages  # noqa: F401  (rejestruje strony)
from .api import api
from .db import SECRET_KEY

ui.run_with(api, storage_secret=SECRET_KEY, title="Dziennik treningów")
app = api
