# TrainVault – dziennik treningów biegowych i siłowych

Python · FastAPI + NiceGUI (jeden proces) · SQLAlchemy · Alembic · MySQL.

## Baza danych
Tabele z propozycji: `training_type`, `training`, `running_details`, `exercise`, `training_exercise`, `exercise_set`
(relacje i kolumny jak w dokumentacji) + `user` (logowanie; `training.user_id`, `exercise.user_id` dla własnych ćwiczeń).
Kasowanie treningu kaskadowo usuwa dane biegu, ćwiczenia i serie (FK ON DELETE CASCADE).

## Uruchomienie (Docker)
    docker compose up --build
Aplikacja: http://localhost:8080 · dokumentacja API: http://localhost:8080/docs (HTTP Basic).

## Uruchomienie lokalne
    python -m venv .venv && .venv/bin/pip install -r requirements.txt
    export DATABASE_URL=mysql+pymysql://user:haslo@localhost:3306/trainvault
    .venv/bin/alembic upgrade head
    .venv/bin/uvicorn app.main:app --port 8080

## Hosting
Dockerfile gotowy pod Render/Railway/Fly.io. Ustaw `DATABASE_URL` (zewnętrzny MySQL, np. Aiven), `SECRET_KEY`, `PORT`.
