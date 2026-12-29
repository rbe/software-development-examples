import sqlite3


def income(day):
    database = sqlite3.connect("ferry.db")
    rows = database.execute("SELECT price FROM tickets WHERE day = ?", (day,))
    return sum(price for (price,) in rows)


print(income("2026-07-03"))
