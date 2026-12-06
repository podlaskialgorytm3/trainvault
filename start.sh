#!/usr/bin/env bash
# Uruchamia MySQL (Docker, port 3307), migracje i aplikację. Zatrzymanie aplikacji: Ctrl+C.
cd "$(dirname "$0")"
if docker ps -a --format '{{.Names}}' | grep -qx trainvault-db; then
  docker start trainvault-db >/dev/null
else
  docker run -d --name trainvault-db -e MYSQL_DATABASE=trainvault -e MYSQL_USER=trainvault \
    -e MYSQL_PASSWORD=trainvault -e MYSQL_ROOT_PASSWORD=root -p 3307:3306 mysql:8.0 >/dev/null
fi
echo 'Czekam na MySQL...'
until docker exec trainvault-db mysqladmin ping -uroot -proot --silent 2>/dev/null; do sleep 2; done
export DATABASE_URL=mysql+pymysql://trainvault:trainvault@127.0.0.1:3307/trainvault
.venv/bin/alembic upgrade head
echo 'Aplikacja: http://localhost:8080'
.venv/bin/uvicorn app.main:app --port 8080
