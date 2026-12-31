# Two people sell strings at the same moment, each over a connection of their own: python3 trials/lost.py careless
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def careless(ludmila, pavel):
    one = ludmila.execute("SELECT number FROM stock").fetchone()[0]
    two = pavel.execute("SELECT number FROM stock").fetchone()[0]
    ludmila.execute("UPDATE stock SET number = ?", (one - 3,))
    pavel.execute("UPDATE stock SET number = ?", (two - 2,))


def transaction(ludmila, pavel):
    ludmila.execute("BEGIN")
    pavel.execute("BEGIN")
    one = ludmila.execute("SELECT number FROM stock").fetchone()[0]
    two = pavel.execute("SELECT number FROM stock").fetchone()[0]
    ludmila.execute("UPDATE stock SET number = ?", (one - 3,))
    ludmila.execute("COMMIT")
    pavel.execute("UPDATE stock SET number = ?", (two - 2,))
    pavel.execute("COMMIT")


def onestep(ludmila, pavel):
    ludmila.execute("UPDATE stock SET number = number - ?", (3,))
    pavel.execute("UPDATE stock SET number = number - ?", (2,))


way = {"careless": careless, "transaction": transaction, "onestep": onestep}[sys.argv[1]]
file = Path("stock.db")
file.unlink(missing_ok=True)
with (closing(sqlite3.connect(file, autocommit=True)) as ludmila,
      closing(sqlite3.connect(file, autocommit=True)) as pavel):
    ludmila.execute("PRAGMA journal_mode = WAL")
    ludmila.execute("CREATE TABLE stock (number INTEGER NOT NULL)")
    ludmila.execute("INSERT INTO stock VALUES (10)")
    try:
        way(ludmila, pavel)
    except sqlite3.OperationalError as error:
        print("Refused:", error)
    print("Strings left:", ludmila.execute("SELECT number FROM stock").fetchone()[0])
