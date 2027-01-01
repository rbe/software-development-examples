"""With the folder `collection` beside the programs: `make`, then `make test` and `make race`; the service: `AIMEE_NOTES=collection bin/aimeed`; the instruments: `sqlite3 school.db ".read school.sql"`"""
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unicodedata
from contextlib import closing
from importlib.util import find_spec
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
# What differs between the systems: beside this folder in the examples repository, in tools/examples in the book.
sys.path.append(str(next(HERE / up for up in ("..", "../../../tools/examples") if (HERE / up / "systems.py").is_file())))
import systems
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, **more):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8", **more}
    return subprocess.run(systems.command(folder, command), cwd=folder, capture_output=True, encoding="utf-8", timeout=600, env=env)


def refused(database, command):
    try:
        database.execute(command)
    except sqlite3.IntegrityError as error:
        return str(error)
    return "accepted"


def school(folder):
    with closing(sqlite3.connect(folder / "school.db", autocommit=True)) as db:
        db.executescript((folder / "school.sql").read_text(encoding="utf-8"))
        rows = lambda command: db.execute(command).fetchall()
        check("a family that does not exist", "FOREIGN KEY constraint failed",
              refused(db, "INSERT INTO loans (instrument_id, family_id, since) VALUES (2, 9, '2026-10-05')"))
        check("a cello in two places", "UNIQUE constraint failed: loans.instrument_id",
              refused(db, "INSERT INTO loans (instrument_id, family_id, since) VALUES (3, 3, '2026-10-05')"))
        check("violins", [("1/2",), ("1/4",)], rows("SELECT size FROM instruments WHERE kind = 'violin' ORDER BY size"))
        check("counted by kind", [("cello", 1), ("clarinet", 1), ("violin", 2)],
              rows("SELECT kind, count(*) FROM instruments GROUP BY kind ORDER BY kind"))
        check("= NULL finds nothing", [], rows("SELECT id FROM loans WHERE returned = NULL"))
        check("IS NULL finds two", [(2,), (3,)], rows("SELECT id FROM loans WHERE returned IS NULL ORDER BY id"))
        check("who has what", [("cello", "Brandt", "555 0142"), ("violin", "Okafor", "555 0117")], rows("""
            SELECT instruments.kind, families.name, families.phone
            FROM loans
            JOIN instruments ON instruments.id = loans.instrument_id
            JOIN families ON families.id = loans.family_id
            WHERE loans.returned IS NULL
            ORDER BY instruments.kind"""))
        check("what is free", [("violin", "1/2"), ("clarinet", "full")], rows("""
            SELECT kind, size
            FROM instruments
            LEFT JOIN loans ON loans.instrument_id = instruments.id AND loans.returned IS NULL
            WHERE loans.id IS NULL
            ORDER BY instruments.id"""))

    def lent():
        with closing(sqlite3.connect(folder / "school.db")) as db:
            return db.execute("SELECT instrument_id FROM loans WHERE family_id = 2 AND returned IS NULL").fetchall()

    result = run(folder, "go", "run", "trials/halfway.go", "together", BREAK="yes")
    check("broken off in a transaction", (True, "The power fails.\n", [(1,)]), (result.returncode != 0, result.stdout, lent()))
    result = run(folder, "go", "run", "trials/halfway.go", "together")
    check("swapped in a transaction", ("Swapped.\n", [(2,)]), (result.stdout, lent()))
    (folder / "school.db").unlink()
    with closing(sqlite3.connect(folder / "school.db")) as db:
        db.executescript((folder / "school.sql").read_text(encoding="utf-8"))
    run(folder, "go", "run", "trials/halfway.go", BREAK="yes")
    check("broken off without one", [], lent())


def aimee(folder):
    check("make", 0, systems.make(run, folder).returncode)
    if not systems.WINDOWS:
        check("a second make does nothing", True, systems.nothing_to_do(run(folder, "make").stdout))
    tests = systems.make(run, folder, "test")
    check("make test", (0, "50 passed, 3 xfailed"), (tests.returncode, tests.stdout.splitlines()[-1].split(" in ")[0]))
    check("make race", 0, systems.make(run, folder, "race").returncode)


class Service:
    """aimeed on a free port, with its notes in the folder practice."""

    def __init__(self, folder):
        env = {**os.environ, "AIMEE_NOTES": "practice", "AIMEE_INTERVAL": "50ms", "AIMEE_PORT": "0"}
        self.process = systems.start(folder, "bin/aimeed", env=env, stdout=subprocess.PIPE, encoding="utf-8")
        self.start = []
        while not self.start or not self.start[-1].startswith("Listening on "):
            line = self.process.stdout.readline()
            if line == "":
                raise RuntimeError(f"aimeed ended after {self.start}")
            self.start.append(line.rstrip())
        self.address = self.start[-1].split()[-1]

    def found(self, query):
        with urlopen(f"{self.address}/search?q={quote(query)}", timeout=10) as answer:
            return [hit["source"] for hit in json.load(answer)["hits"]]

    def add(self, title, text):
        body = json.dumps({"title": title, "text": text}).encode()
        request = Request(f"{self.address}/notes", body, {"Content-Type": "application/json"})
        with urlopen(request, timeout=10) as answer:
            return json.load(answer)["name"]

    def end(self, how):
        how(self.process)
        rest = self.process.communicate(timeout=15)[0]
        return rest


def the_service(folder):
    notes = folder / "practice"
    shutil.copytree(folder / "collection", notes)
    service = Service(folder)
    check("the notes are stored", (["Watching practice: 40 notes"], True),
          (service.start[:1], bool(re.fullmatch(r"Stored in aimee.db: 40 notes, after \d+ ms", service.start[1]))))
    check("a query", ["2026-05-23-terrace-boards.txt", "2026-06-11-roof-cafe.txt"], service.found("terrace not winter"))
    check("an injection is only strange words", [], service.found("x' OR '1'='1"))
    name = service.add("Ladder", "A zebra stands on it.")
    (notes / "2026-08-30-bins.txt").unlink()
    check("a deleted note", "deleted: 2026-08-30-bins.txt\n", service.process.stdout.readline())
    service.end(lambda process: process.kill())

    (notes / "2026-08-22-wine-bar.txt").unlink()
    service = Service(folder)
    check("after a kill, everything is there", ("deleted: 2026-08-22-wine-bar.txt", [name]), (service.start[1], service.found("zebra")))
    check("the note without a file", False, (notes / name).exists())
    check("it stops cleanly", "Stopped.\n", service.end(systems.stop))


def values(folder):
    count = lambda text: run(folder, "go", "run", "trials/careless.go", "copy.db", text)
    shutil.copy(folder / "aimee.db", folder / "copy.db")
    check("careless, a title", True, count("Terrace boards").stdout.endswith("Found: 1\n"))
    check("careless, an apostrophe", True, "syntax error" in count("Jana's birthday").stderr)
    check("careless, every note", True, count("x' OR '1'='1").stdout.endswith("Found: 39\n"))
    count("x'; UPDATE documents SET text = ''; --")
    with closing(sqlite3.connect(folder / "copy.db")) as db:
        check("careless, all texts are gone", [(39,)], db.execute("SELECT count(*) FROM documents WHERE text = ''").fetchall())
    expected = "2026-01-25-winter-terrace.txt 2\n2026-05-23-terrace-boards.txt 2\n2026-06-11-roof-cafe.txt 1\n"
    rust = ("cargo", "run", "-q", "--locked", "--manifest-path", "trials/Cargo.toml", "--")
    for language, command in (("Python", (sys.executable, "trials/careful.py")), ("Rust", rust)):
        check(f"careful in {language}", expected, run(folder, *command, "aimee.db", "terrace").stdout)
        result = run(folder, *command, "aimee.db", "x' OR '1'='1")
        check(f"injection in {language}", (0, ""), (result.returncode, result.stdout))


def two_at_once(folder):
    for way, expected in (("careless", "Strings left: 8\n"), ("transaction", "Refused: database is locked\nStrings left: 7\n"),
                          ("onestep", "Strings left: 5\n")):
        check(f"two sellers, {way}", expected, run(folder, sys.executable, "trials/lost.py", way).stdout)
    lines = run(folder, sys.executable, "trials/queries.py", "aimee.db").stdout.splitlines()
    check("queries for a list of 39 documents", ["one_by_one, queries: 40", "at_once, queries: 1", "same list: True"],
          [line.rsplit(", ", 1)[0] if "ms" in line else line for line in lines])


def the_trap(folder):
    source = folder / "query" / "sql.go"
    text = source.read_text(encoding="utf-8")
    source.write_text(text.replace("(date IS NOT NULL AND date >= ?)", "date >= ?"), encoding="utf-8")
    result = run(folder, "go", "test", "-run", "SameAnswers", "./store")
    check("without IS NOT NULL, the twin disagrees", (True, True), (result.returncode != 0, "the index says" in result.stdout))
    source.write_text(text, encoding="utf-8")


def owner(folder):
    # A NOT NULL column without a default fits an empty table only.
    for rows, expected in ((0, "accepted"), (1, "Cannot add a NOT NULL column with default value NULL")):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE documents (name TEXT)")
            db.executemany("INSERT INTO documents VALUES (?)", [("a.txt",)] * rows)
            try:
                db.execute("ALTER TABLE documents ADD COLUMN owner TEXT NOT NULL")
                found = "accepted"
            except sqlite3.OperationalError as error:
                found = str(error)
            check(f"a column owner, {rows} rows", expected, found)


if unicodedata.unidata_version != "16.0.0":
    print("This test needs a Python with the tables of Unicode 16, as the Rust library has them, such as Python 3.14.")
    sys.exit(77)
if None in (*map(shutil.which, systems.TOOLS), find_spec("pytest")):
    print("This test needs Go, Rust with Cargo, make, a C compiler and pytest.")
    sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary) / "aimee"
    shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("__pycache__", "bin", "target", "big", "collection", "practice", "*.db*"))
    shutil.copytree(COLLECTION, folder / "collection")
    for place, command in (("splitter", ("cargo", "fetch", "--locked")), ("trials", ("cargo", "fetch", "--locked")), (".", ("go", "mod", "download"))):
        fetched = run(folder / place, *command)
        if fetched.returncode != 0:
            print("This test needs libraries from the network, and they could not be fetched:", fetched.stderr, sep="\n")
            sys.exit(77)
    aimee(folder)
    the_service(folder)
    values(folder)
    two_at_once(folder)
    the_trap(folder)
    school(folder)
    owner(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
