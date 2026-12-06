"""Skrypt generujący zrzuty ekranu do sprawozdania (aplikacja + MySQL przez gniazdo unix)."""
import html
import os
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path("/home/podlaskialgorytm/Coding/trainvault")
sys.path.insert(0, str(ROOT))
OUT = ROOT / "report" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)
PORT = 8766
BASE = f"http://127.0.0.1:{PORT}"
SOCK = "/tmp/mysqld.sock"
DB_URL = f"mysql+pymysql://app:app@localhost/dziennik?unix_socket={SOCK}"
ENV = dict(os.environ, DATABASE_URL=DB_URL)


def mysql(sql: str) -> str:
    r = subprocess.run(
        [
            "mysql",
            "--no-defaults",
            "-uroot",
            f"-S{SOCK}",
            "--default-character-set=utf8mb4",
            "-t",
            "dziennik",
            "-e",
            sql,
        ],
        capture_output=True,
        text=True,
    )
    return (r.stdout + r.stderr).rstrip()


def reset_and_seed():
    subprocess.run(
        [
            "mysql",
            "--no-defaults",
            "-uroot",
            f"-S{SOCK}",
            "-e",
            "DROP DATABASE IF EXISTS dziennik; "
            "CREATE DATABASE dziennik CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; "
            "GRANT ALL ON dziennik.* TO 'app'@'%';",
        ],
        check=True,
    )
    subprocess.run([".venv/bin/alembic", "upgrade", "head"], cwd=ROOT, env=ENV, check=True)

    os.environ["DATABASE_URL"] = DB_URL
    from fastapi.testclient import TestClient
    from app.main import app

    c = TestClient(app)
    c.post("/api/register", json={"username": "michal_kozak", "password": "haslo123"})
    c.post("/api/register", json={"username": "anna_nowak", "password": "haslo123"})
    A = ("michal_kozak", "haslo123")
    B = ("anna_nowak", "haslo123")

    ex = {}
    for n, g, w in [
        ("Przysiad ze sztangą", "nogi", True),
        ("Wyciskanie leżąc", "klatka piersiowa", True),
        ("Martwy ciąg", "plecy", True),
        ("Podciąganie na drążku", "plecy", False),
    ]:
        ex[n] = c.post(
            "/api/exercises", json={"name": n, "muscle_group": g, "uses_weight": w}, auth=A
        ).json()["id"]

    def add_run(auth, d, km, p, hr, desc, notes=None):
        r = c.post(
            "/api/trainings",
            auth=auth,
            json={
                "training_type": "Bieg",
                "training_date": d,
                "notes": notes,
                "running": {
                    "distance_km": km,
                    "pace": p,
                    "average_heart_rate": hr,
                    "run_description": desc,
                },
            },
        )
        assert r.status_code == 201, r.text

    def add_strength(auth, d, items, notes=None):
        r = c.post(
            "/api/trainings",
            auth=auth,
            json={
                "training_type": "Siłowy",
                "training_date": d,
                "notes": notes,
                "exercises": [{"exercise_id": ex[n], "sets": s} for n, s in items],
            },
        )
        assert r.status_code == 201, r.text

    S = lambda *p: [{"repetitions": r, "weight_kg": w} if w else {"repetitions": r} for r, w in p]

    add_run(A, "2026-11-28", 12.5, "5:30", 150, "long run", "Spokojne wybieganie w lesie")
    add_strength(
        A,
        "2026-11-30",
        [
            ("Przysiad ze sztangą", S((5, 100), (5, 105), (5, 110))),
            ("Wyciskanie leżąc", S((8, 60), (8, 62.5), (6, 65))),
            ("Podciąganie na drążku", S((10, None), (8, None), (7, None))),
        ],
        "Dobry trening nóg, klatki i pleców",
    )
    add_run(A, "2026-12-01", 5.0, "4:55", 164, "interwały 5x1000 m", "Mocny akcent tempowy")
    add_run(B, "2026-12-02", 6.0, "5:45", 146, "bieg regeneracyjny", "Trening drugiego użytkownika")
    add_strength(
        A,
        "2026-12-03",
        [
            ("Martwy ciąg", S((5, 120), (5, 125), (3, 130))),
            ("Podciąganie na drążku", S((9, None), (8, None))),
        ],
        "Ciężkie ciągi klasyczne",
    )
    add_strength(
        A,
        "2026-12-05",
        [
            ("Podciąganie na drążku", S((12, None), (10, None))),
            ("Przysiad ze sztangą", S((10, 60), (10, 60))),
        ],
        "Trening do usunięcia (test kaskady)",
    )


def term_image(term_page, name: str, blocks: list[tuple[str, str]]):
    """Renderuje wynik sesji klienta mysql w oknie terminala."""
    spans = ['<span class="prompt">~$ mysql -u app -p dziennik</span>']
    for cmd, res in blocks:
        spans.append("")
        cmd_idx = 0
        for l in cmd.strip().split("\n"):
            esc = html.escape(l)
            if l.startswith("--"):
                spans.append(f'<span class="comment">{esc}</span>')
            else:
                pref = "mysql&gt; " if cmd_idx == 0 else "    -&gt; "
                cmd_idx += 1
                spans.append(f'<span class="prompt">{pref}{esc}</span>')
        if res:
            for l in res.split("\n"):
                spans.append(html.escape(l))
    content = "\n".join(spans)
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
      body {{ margin: 0; padding: 0; background: transparent; }}
      #term {{
        display: inline-block; min-width: 880px;
        background: #1c1e26; color: #e5e9f0;
        font-family: 'DejaVu Sans Mono', monospace; font-size: 13.5px; line-height: 1.38;
        border-radius: 8px; overflow: hidden; border: 1px solid #343846;
      }}
      .bar {{
        background: #282c37; padding: 7px 14px; color: #abb2bf;
        font-family: sans-serif; font-size: 12px; border-bottom: 1px solid #343846;
      }}
      pre {{ margin: 0; padding: 14px 20px 18px 20px; white-space: pre; }}
      .prompt {{ color: #8be98b; font-weight: 600; }}
      .comment {{ color: #82aaff; font-style: italic; }}
    </style></head><body>
      <div id="term"><div class="bar">mysql — dziennik (MySQL 8.0)</div><pre>{content}</pre></div>
    </body></html>"""
    term_page.set_content(doc)
    term_page.locator("#term").screenshot(path=str(OUT / name))


def pick(page, label, option):
    page.get_by_label(label, exact=False).first.click()
    page.wait_for_timeout(250)
    page.get_by_role("option", name=option, exact=False).first.click()


def run():
    swagger_css = Path("/tmp/swagger/swagger-ui.css").read_bytes()
    swagger_js = Path("/tmp/swagger/swagger-ui-bundle.js").read_bytes()

    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 1100, "height": 560}, locale="pl-PL", device_scale_factor=2)
        pg = ctx.new_page()

        pg.route(
            "**/swagger-ui.css",
            lambda route: route.fulfill(status=200, content_type="text/css", body=swagger_css),
        )
        pg.route(
            "**/swagger-ui-bundle.js",
            lambda route: route.fulfill(status=200, content_type="application/javascript", body=swagger_js),
        )
        pg.route("**/favicon.png", lambda route: route.abort())

        tpg = b.new_context(viewport={"width": 1600, "height": 1400}, device_scale_factor=2).new_page()
        shot = lambda n: pg.screenshot(path=str(OUT / n))

        # 01 - logowanie
        pg.goto(BASE + "/login")
        pg.wait_for_timeout(1500)
        pg.get_by_label("Login").fill("michal_kozak")
        pg.get_by_label("Hasło").fill("haslo123")
        pg.wait_for_timeout(200)
        shot("01-logowanie.png")
        pg.get_by_role("button", name="Zaloguj").click()
        pg.wait_for_url(BASE + "/")
        pg.wait_for_timeout(1200)

        # 02 - ćwiczenia
        pg.set_viewport_size({"width": 1200, "height": 620})
        pg.goto(BASE + "/exercises")
        pg.wait_for_timeout(1200)
        shot("02-cwiczenia.png")

        # 03 - nowy bieg & 05 - walidacja
        pg.set_viewport_size({"width": 1200, "height": 880})
        pg.goto(BASE + "/training/new")
        pg.wait_for_timeout(1200)
        pg.get_by_label("Data").fill("2026-12-04")
        pg.get_by_label("Dystans (km)").fill("8.5")
        pg.get_by_label("Tempo").fill("5:15")
        pg.get_by_label("Średnie tętno").fill("155")
        pg.get_by_label("Opis biegu").fill("bieg ciągły (tempo run)")
        pg.get_by_label("Notatki").fill("Równe tempo na całej trasie")
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(300)
        shot("03-nowy-bieg.png")

        # walidacja: zły dystans i tempo
        pg.get_by_label("Dystans (km)").fill("0")
        pg.get_by_label("Tempo").fill("abc")
        pg.get_by_role("button", name="Zapisz").click()
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(800)
        shot("05-walidacja.png")
        pg.wait_for_timeout(5200)

        pg.get_by_label("Dystans (km)").fill("8.5")
        pg.get_by_label("Tempo").fill("5:15")
        pg.get_by_role("button", name="Zapisz").click()
        pg.wait_for_url(BASE + "/")
        pg.wait_for_timeout(900)

        # 04 - trening siłowy (ćwiczenie z kg + ćwiczenie bez kg)
        pg.set_viewport_size({"width": 1200, "height": 1060})
        pg.goto(BASE + "/training/new")
        pg.wait_for_timeout(1200)
        pg.get_by_label("Data").fill("2026-12-06")
        pick(pg, "Rodzaj treningu", "Siłowy")
        pg.wait_for_timeout(400)
        pg.get_by_role("button", name="Dodaj ćwiczenie").click()
        pg.wait_for_timeout(400)
        pick(pg, "Ćwiczenie 1", "Przysiad ze sztangą")
        pg.wait_for_timeout(400)
        pg.get_by_label("Powtórzenia").first.fill("8")
        pg.get_by_label("Ciężar (kg)").first.fill("80")
        pg.get_by_role("button", name="Dodaj serię").first.click()
        pg.wait_for_timeout(300)
        pg.get_by_label("Powtórzenia").nth(1).fill("8")
        pg.get_by_label("Ciężar (kg)").nth(1).fill("85")

        pg.get_by_role("button", name="Dodaj ćwiczenie").click()
        pg.wait_for_timeout(400)
        pick(pg, "Ćwiczenie 2", "Podciąganie na drążku")
        pg.wait_for_timeout(400)
        pg.get_by_label("Powtórzenia").nth(2).fill("10")
        pg.get_by_label("Notatki").fill("Góra-dół, dobra dynamika")
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(300)
        shot("04-nowy-silowy.png")
        pg.get_by_role("button", name="Zapisz").click()
        pg.wait_for_url(BASE + "/")
        pg.wait_for_timeout(1200)

        # 06 - historia
        pg.set_viewport_size({"width": 1280, "height": 700})
        pg.wait_for_timeout(300)
        shot("06-historia.png")

        # 07 - filtrowanie
        pg.set_viewport_size({"width": 1280, "height": 540})
        pg.get_by_label("Od", exact=True).fill("2026-11-28")
        pg.get_by_label("Do", exact=True).fill("2026-12-05")
        pick(pg, "Rodzaj", "Bieg")
        pg.get_by_role("button", name="Filtruj").click()
        pg.wait_for_timeout(900)
        shot("07-filtrowanie.png")
        pg.get_by_role("button", name="Wyczyść").click()
        pg.wait_for_timeout(900)

        # 08 - szczegóły treningu siłowego (2026-11-30)
        pg.set_viewport_size({"width": 1280, "height": 900})
        pg.wait_for_timeout(300)
        pg.get_by_role("row").filter(has_text="2026-11-30").click()
        pg.wait_for_timeout(800)
        shot("08-szczegoly.png")
        pg.get_by_role("button", name="Zamknij").click()
        pg.wait_for_timeout(400)

        # 09 - edycja (2026-12-03: 2 ćwiczenia, mieści się w całości)
        pg.set_viewport_size({"width": 1200, "height": 1060})
        pg.get_by_role("row").filter(has_text="2026-12-03").get_by_role("button").first.click()
        pg.wait_for_url("**/edit")
        pg.wait_for_timeout(1200)
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(300)
        shot("09-edycja.png")

        # 11-13 - baza: stan przed usunięciem
        term_image(
            tpg,
            "11-baza-tabele.png",
            [
                ("SHOW TABLES;", mysql("SHOW TABLES;")),
                ("DESCRIBE training;", mysql("DESCRIBE training;")),
                ("DESCRIBE exercise_set;", mysql("DESCRIBE exercise_set;")),
            ],
        )
        q1 = "SELECT * FROM training_type;"
        q2 = "SELECT id, user_id, training_type_id, training_date, notes FROM training;"
        q3 = "SELECT * FROM running_details;"
        q4 = "SELECT * FROM exercise_set LIMIT 8;"
        term_image(tpg, "12-baza-dane.png", [(q, mysql(q)) for q in (q1, q2, q3, q4)])

        qj = (
            "SELECT t.training_date, e.name, s.set_number, s.repetitions, s.weight_kg\n"
            "FROM training t\n"
            "JOIN training_exercise te ON te.training_id = t.id\n"
            "JOIN exercise e           ON e.id = te.exercise_id\n"
            "JOIN exercise_set s       ON s.training_exercise_id = te.id\n"
            "ORDER BY t.training_date, te.order_no, s.set_number LIMIT 14;"
        )
        term_image(tpg, "13-baza-join.png", [(qj, mysql(qj))])

        tid = mysql("SELECT id FROM training WHERE notes LIKE 'Trening do usuni%';").split("\n")[-2].strip("| ")
        qc = (
            f"SELECT 'training' AS tabela, COUNT(*) AS liczba_wierszy FROM training WHERE id = {tid}\n"
            f"UNION ALL SELECT 'training_exercise', COUNT(*) FROM training_exercise WHERE training_id = {tid}\n"
            f"UNION ALL SELECT 'exercise_set', COUNT(*) FROM exercise_set WHERE training_exercise_id IN\n"
            f"  (SELECT id FROM training_exercise WHERE training_id = {tid});"
        )
        before = mysql(qc)

        # 10 - usuwanie w UI
        pg.set_viewport_size({"width": 1280, "height": 700})
        pg.goto(BASE + "/")
        pg.wait_for_timeout(1200)
        pg.get_by_role("row").filter(has_text="2026-12-05").get_by_role("button").nth(1).click()
        pg.wait_for_timeout(600)
        shot("10-usuwanie.png")
        pg.get_by_role("button", name="Usuń").click()
        pg.wait_for_timeout(1000)
        after = mysql(qc)
        term_image(
            tpg,
            "14-baza-kaskada.png",
            [
                ("-- Stan powiazanych rekordow PRZED usunieciem treningu (id = " + tid + ")\n" + qc, before),
                ("-- Stan powiazanych rekordow PO usunieciu treningu w aplikacji", after),
                (
                    "-- Katalog cwiczen pozostaje nienaruszony:\nSELECT id, name, muscle_group, uses_weight FROM exercise;",
                    mysql("SELECT id, name, muscle_group, uses_weight FROM exercise;"),
                ),
            ],
        )

        # 15 - Swagger UI (/docs)
        pg.set_viewport_size({"width": 1240, "height": 860})
        pg.goto(BASE + "/docs")
        pg.wait_for_timeout(2000)
        shot("15-api-docs.png")
        b.close()


def main():
    reset_and_seed()
    srv = subprocess.Popen(
        [".venv/bin/uvicorn", "app.main:app", "--port", str(PORT)],
        env=ENV,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        cwd=str(ROOT),
    )
    time.sleep(5)
    try:
        run()
    finally:
        srv.terminate()
        srv.wait(timeout=5)


if __name__ == "__main__":
    main()
