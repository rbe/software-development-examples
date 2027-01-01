"""With the folder `collection` beside the programs: `make`, then `make test` and `make race`; the small programs: `go run ./parts/jobs`, `python3 parts/log_dict.py`, `rustc --edition 2024 parts/ways.rs`; `go test ./parts/frozen` must fail"""
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unicodedata
from http.client import HTTPConnection
from importlib.util import find_spec
from pathlib import Path
from urllib.parse import quote, urlencode

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
# What differs between the systems: beside this folder in the examples repository, in tools/examples in the book.
sys.path.append(str(next(HERE / up for up in ("..", "../../../tools/examples") if (HERE / up / "systems.py").is_file())))
import systems
PASSWORD = "correct horse battery staple"
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, typed=None, **more):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8", **more}
    return subprocess.run(systems.command(folder, command), cwd=folder, input=typed, capture_output=True, encoding="utf-8", timeout=600, env=env)


def aimee(folder):
    check("make", 0, systems.make(run, folder).returncode)
    if not systems.WINDOWS:
        check("a second make does nothing", True, systems.nothing_to_do(run(folder, "make").stdout))
    tests = systems.make(run, folder, "test")
    check("make test", (0, "51 passed, 3 xfailed"), (tests.returncode, tests.stdout.splitlines()[-1].split(" in ")[0]))
    check("make race", 0, systems.make(run, folder, "race").returncode)
    check("practice.go is in order", 0, run(folder, "go", "vet", "trials/practice.go").returncode)
    (folder / "imported").mkdir()
    result = run(folder, "bin/aimee-import", "imported", "samples/club.ics", "samples/beds.md")
    check("aimee-import", "2026-05-14-book-club.txt\n2026-06-11-picnic-at-the-river.txt\n2026-03-15-raised-beds-the-plan.txt\n", result.stdout)


def arrows(folder):
    """An import may only lead to a package that stands further down."""
    layers = [["cmd/aimeed", "cmd/aimee-query", "cmd/aimee-import"], ["web"], ["api"], ["search"], ["store/sqlite", "store/memory", "store/storetest"],
              ["store"], ["importer", "reader", "watch"], ["document"], ["query"]]
    layer = {name: number for number, names in enumerate(layers) for name in names}
    for name in layer:
        result = run(folder, "go", "list", "-f", '{{join .Imports " "}}', "./" + name)
        own = [path.removeprefix("example.org/aimee/") for path in result.stdout.split() if path.startswith("example.org/")]
        check(f"the arrows of {name}: {' '.join(own)}", True, result.returncode == 0 and all(layer[to] > layer[name] for to in own))


class Service:
    """aimeed on a free port, with a user who is logged in."""

    def __init__(self, folder):
        env = {**os.environ, "AIMEE_NOTES": "collection", "AIMEE_PORT": "0"}
        self.process = systems.start(folder, "bin/aimeed", env=env,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
        self.start = ""
        while "Listening on " not in self.start:
            line = self.process.stdout.readline()
            if line == "":
                raise RuntimeError("aimeed ended at the start:\n" + self.start)
            self.start += line
        self.host = self.start.split("//")[-1].strip()
        answer, _ = self.ask("POST", "/login", {"name": "noor", "password": PASSWORD})
        self.cookie = answer.headers.get_all("Set-Cookie")[0].split(";")[0]

    cookie = ""

    def ask(self, method, path, form=None):
        connection = HTTPConnection(self.host, timeout=10)
        connection.request(method, path, urlencode(form) if form else None,
                           {"Cookie": self.cookie, "Content-Type": "application/x-www-form-urlencoded"})
        answer = connection.getresponse()
        text = answer.read().decode()
        connection.close()
        return answer, text

    def titles(self, words):
        return [hit["title"] for hit in json.loads(self.ask("GET", "/search?q=" + quote(words))[1])["hits"]]

    def stop(self):
        systems.stop(self.process)
        return self.process.communicate(timeout=15)[0]


def the_service(folder):
    check("a user", 0, run(folder, "bin/aimeed", "user", "noor", typed=PASSWORD + "\n").returncode)
    broken = folder / "collection" / "broken.txt"
    broken.write_bytes(b"Caf\xe9")
    service = Service(folder)
    try:
        check("a broken file fails, the others are stored", (True, True),
              ("Skipped: broken.txt is not in UTF-8\n" in service.start, "Stored in aimee.db: 40 notes, after " in service.start))
        for words in ("terrace", "river", "book", "garden", "winter"):
            result = run(folder, sys.executable, "aimee.py", "--notes", "collection", "search", words)
            titles = service.titles(words)
            places = [result.stdout.find(title) for title in titles]
            check(f"{words}: the order of aimee.py", (True, True), (len(titles) > 0, -1 not in places and places == sorted(places)))
        _, text = service.ask("GET", "/?q=" + quote("terrace and not winter"))
        check("the page", ("Notes found: 2", ["Terrace boards", "Café on the roof"]),
              (re.search(r'role="status">([^<]*)<', text)[1], re.findall(r'<a href="/note/[^"]+">([^<]+)</a>', text)))
        check("river", ["Bank", "Beer garden by the river"], service.titles("river"))
    finally:
        rest = service.stop()
    check("it stops cleanly", True, rest.endswith("Stopped.\n"))
    broken.unlink()


def replaced(path, old, new):
    text = path.read_text(encoding="utf-8")
    check(f"{path.name} has the place to change once", 1, text.count(old))
    path.write_text(text.replace(old, new), encoding="utf-8")
    return text


def refused(folder, path, old, new, command, *words):
    """The change must make the command fail with these words."""
    text = replaced(folder / path, old, new)
    result = run(folder, *command)
    found = [word for word in words if word in result.stdout + result.stderr]
    check(f"{path} changed: {words[0]}", (True, list(words)), (result.returncode != 0, found))
    (folder / path).write_text(text, encoding="utf-8")


def principles(folder):
    for name in ("search", "api", "web"):
        needed = run(folder, "go", "list", "-deps", "./" + name).stdout
        check(f"{name} needs no SQLite", (True, False), ("example.org/aimee/store\n" in needed, "sqlite" in needed))
    check("aimeed needs it", True, "modernc.org/sqlite\n" in run(folder, "go", "list", "-deps", "./cmd/aimeed").stdout)
    refused(folder, "web/pages.go", "\thits, err := search.Find(", '\ts.notes.Delete("a.txt")\n\thits, err := search.Find(',
            ("go", "build", "./web"), "s.notes.Delete undefined")
    refused(folder, "store/memory/memory.go", 'return store.Note{}, fmt.Errorf("note %q: %w", name, fs.ErrNotExist)',
            "return store.Note{}, nil", ("go", "test", "./store/memory"), "TestContract/replace_and_delete", "after Delete: <nil>")
    refused(folder, "cmd/aimeed/follow.go", "\td.Index()\n", "", ("go", "test", "./cmd/aimeed"), "is read and not indexed")


def your_turn(folder):
    """The patch empties the function that the reader writes, and the tests notice."""
    check("the patch", 0, run(folder, "git", "apply", "parts/your_turn.patch").returncode)
    result = run(folder, "go", "test", "./store/memory")
    check("the empty function is red", (1, True), (result.returncode, "TestContract/same_answers_as_query.Match" in result.stdout))
    check("the patch taken back", 0, run(folder, "git", "apply", "-R", "parts/your_turn.patch").returncode)
    check("our function is green", 0, run(folder, "go", "test", "./store/memory").returncode)


def parts(folder):
    check("jobs", "14 May: Book club, since June: false\n3 July: Ferry, since June: true\n14 July: Picnic, since June: false\n",
          run(folder, "go", "run", "./parts/jobs").stdout)
    check("formats", ["beds.md Raised beds Raised beds", "ferry.mail Subject: Ferry times Ferry times"],
          [" ".join(line.split()) for line in run(folder, "go", "run", "./parts/formats").stdout.splitlines()])
    result = run(folder, "go", "test", "./parts/frozen")
    check("the frozen store breaks the contract", (True, True), (result.returncode != 0, "indexed this store is read-only" in result.stdout))
    here = folder / "parts"
    check("ways.rs", 0, run(here, "rustc", "--edition", "2024", "ways.rs").returncode)
    check("ways", '42 notes\nSome(2) Some("bank")\n', run(here, "./ways").stdout)
    check("log_dict.py", "3 notes, in the log: ['a.txt']\n", run(here, sys.executable, "log_dict.py").stdout)
    check("log_field.py", "3 notes, in the log: ['a.txt', 'b.txt', 'c.txt']\n", run(here, sys.executable, "log_field.py").stdout)
    here = here / "puzzles"
    with sqlite3.connect(here / "ferry.db") as database:
        database.execute("CREATE TABLE tickets (day TEXT, price INTEGER)")
        database.executemany("INSERT INTO tickets VALUES ('2026-07-03', ?)", [(12,), (3,)])
    database.close()
    for name, expected in (("a", "3\n"), ("c", "15\n"), ("c_repaired", "15\n"), ("d", "Next ferry: 14:30\n"),
                           ("e", "bicycle       3.00\ntax           0.21\n"), ("b_repaired", "Come in\nPlease wait\n")):
        check(f"puzzle {name}", expected, run(here, sys.executable, name + ".py").stdout)
    result = run(here, sys.executable, "b.py")
    check("puzzle b stops", (1, True), (result.returncode, "no cars at night" in result.stderr))


if unicodedata.unidata_version != "16.0.0":
    print("This test needs a Python with the tables of Unicode 16, as the Rust library has them, such as Python 3.14.")
    sys.exit(77)
if None in (*map(shutil.which, (*systems.TOOLS, "git")), find_spec("pytest")):
    print("This test needs Go, Rust with Cargo, make, Git, a C compiler and pytest.")
    sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary) / "aimee"
    shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("__pycache__", "bin", "target", "big", "collection", "practice", "*.db*"))
    shutil.copytree(COLLECTION, folder / "collection")
    for place, command in (("splitter", ("cargo", "fetch", "--locked")), (".", ("go", "mod", "download"))):
        fetched = run(folder / place, *command)
        if fetched.returncode != 0:
            print("This test needs libraries from the network, and they could not be fetched:", fetched.stderr, sep="\n")
            sys.exit(77)
    parts(folder)
    your_turn(folder)
    aimee(folder)
    arrows(folder)
    the_service(folder)
    principles(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
