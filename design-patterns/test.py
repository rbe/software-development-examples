"""With the folder `collection` beside the programs: `make`, then `make test` and `make race`; the small programs: `go run ./parts/walk`, `go test ./parts/without`, `python3 parts/answers.py`, `rustc --edition 2024 parts/tree.rs`"""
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
        newest = [hit["source"][:10] for hit in json.loads(service.ask("GET", "/search?q=terrace&by=newest")[1])["hits"]]
        check("terrace, the newest first", ["2026-06-11", "2026-05-23", "2026-01-25"], newest)
        check("a note with a file stays", 409, service.ask("POST", "/note/2026-05-14-beer-garden.txt/delete")[0].status)
        page = service.ask("POST", "/new", {"title": "Ladder", "text": "In the attic."})[0].headers["Location"]
        check("delete", 303, service.ask("POST", page + "/delete")[0].status)
        check("it is gone", (404, True), (service.ask("GET", page)[0].status, "Bring back: Ladder" in service.ask("GET", "/")[1]))
        check("undo", page, service.ask("POST", "/undo")[0].headers["Location"])
        check("it is back", True, "In the attic." in service.ask("GET", page)[1])
        check("river", ["Bank", "Beer garden by the river"], service.titles("river"))
    finally:
        rest = service.stop()
    check("a search in the log, without its words", (True, False),
          (re.search(r"^Search, newest: 3 hits in \d+\.\d ms$", rest, re.M) is not None, "terrace" in rest))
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


def patterns(folder):
    refused(folder, "query/visit.go", "\tOr(Or) T\n", "\tOr(Or) T\n\tTitle(Word) T\n",
            ("go", "build", "-gcflags=-e", "./query"), "matcher does not implement", "translator does not implement", "collector does not implement")
    refused(folder, "importer/importer.go", '\t".csv": text(CSV),\n', "", ("go", "test", "./importer"), 'no importer for ".csv"')
    refused(folder, "store/sqlite/users.go", "s.clock().Unix())", "0)", ("go", "test", "./store/sqlite"), "at the end")
    refused(folder, "store/sqlite/sqlite.go", "return store.Restore(note, func(d *document.Document) error { return s.insert(fromNetwork, d) })",
            "return store.Restore(note, func(d *document.Document) error { return s.insert(fromFolder, d) })",
            ("go", "test", "./store/sqlite"), "a restored note has turned into a file")
    visitor, switch = folder / "query" / "wanted.go", folder / "parts" / "without" / "wanted.go"
    old = visitor.read_text(encoding="utf-8")
    new = switch.read_text(encoding="utf-8").replace("package without", "package query").replace('import "example.org/aimee/query"\n', "")
    visitor.write_text(new.replace("query.", ""), encoding="utf-8")
    check("without the visitor in Wanted", 0, run(folder, "go", "test", "./query", "./store/...", "./search", "./api", "./web").returncode)
    visitor.write_text(old, encoding="utf-8")


def parts(folder):
    check("walk", ["opened: 2026-01-06-heating.txt", "opened: 2026-01-11-soup-recipe.md", "opened: 2026-01-19-dentist.txt",
                   "opened: 2026-01-25-winter-terrace.txt", "found: Terrace in winter, 40 files in the folder"],
          run(folder, "go", "run", "./parts/walk").stdout.splitlines())
    check("without", 0, run(folder, "go", "test", "./parts/without").returncode)
    here = folder / "parts"
    check("tree.rs", 0, run(here, "rustc", "--edition", "2024", "tree.rs").returncode)
    check("tree", "the ladder is in the shed: true\nthe ladder is in the cellar: false\n", run(here, "./tree").stdout)
    refused(here, "tree.rs", "    Not(Box<Node>),\n", "    Not(Box<Node>),\n    Title(String),\n",
            ("rustc", "--edition", "2024", "tree.rs"), "E0004", "Title(_)")
    for name, expected in (("answers", "The ladder is in the shed.\n" * 3 + "paid for: 1\n"),
                           ("label", "Wooden train\n42 parts\n"), ("labels", "Wooden train\n42 parts\n")):
        check(name, expected, run(here, sys.executable, name + ".py").stdout)
    lists = []
    for number in (1, 2):
        text = (here / "from-ai" / f"shopping-{number}.md").read_text(encoding="utf-8")
        program = text.split("```python\n")[1].split("```")[0]
        (here / "shopping.py").write_text(program, encoding="utf-8")
        lists.append(run(here, sys.executable, "shopping.py").stdout.strip())
        check(f"shopping {number}: lines", {1: 74, 2: 19}[number], len(program.splitlines()))
        check(f"shopping {number}: the answer shows another order", (True, False),
              ("1 x Milk\n  [ ] 12 x Eggs" in text, "1 x Milk\n  [ ] 12 x Eggs" in lists[-1]))
    check("both print the same list", lists[0], lists[1])
    check("measured.py", True, run(here, sys.executable, "measured.py").stdout.startswith("1 hits in "))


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
    for place, command in (("splitter", ("cargo", "fetch", "--locked")), (".", ("go", "mod", "download"))):
        fetched = run(folder / place, *command)
        if fetched.returncode != 0:
            print("This test needs libraries from the network, and they could not be fetched:", fetched.stderr, sep="\n")
            sys.exit(77)
    parts(folder)
    aimee(folder)
    arrows(folder)
    the_service(folder)
    patterns(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
