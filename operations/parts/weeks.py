"""Makes weeks.db: four invented weeks of questions. In the last one, the provider has put another model behind the same name."""
import sqlite3
from datetime import date, timedelta
from pathlib import Path

Path("weeks.db").unlink(missing_ok=True)
with sqlite3.connect("weeks.db") as database:
    database.execute("CREATE TABLE questions (day TEXT PRIMARY KEY, asked INT, answered INT, unknown INT, read INT, written INT)")
    for number in range(28):
        day = date(2026, 11, 2) + timedelta(days=number)
        asked = (9, 11, 8, 12, 10, 4, 3)[number % 7]
        new = number >= 21
        unknown = asked // 2 if new else asked // 5
        database.execute("INSERT INTO questions VALUES (?, ?, ?, ?, ?, ?)",
                         (day.isoformat(), asked, asked - unknown, unknown, asked * (1010 if new else 590), asked * 35))
