import sqlite3


def income(prices, day):
    return sum(prices(day))


def from_database(day):
    database = sqlite3.connect("ferry.db")
    rows = database.execute("SELECT price FROM tickets WHERE day = ?", (day,))
    return [price for (price,) in rows]


assert income(lambda day: [12, 3, 2], "2026-07-03") == 17  # no database needed
if __name__ == "__main__":
    print(income(from_database, "2026-07-03"))
