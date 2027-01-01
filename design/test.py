"""With the folder `collection` beside the programs: `make`, then `make test` and `make race`; the small programs: `python3 parts/tray.py`, `rustc --edition 2024 parts/states.rs`"""
import json
import os
import re
import shutil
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
    layers = [["cmd/aimeed", "cmd/aimee-query", "cmd/aimee-import"], ["web"], ["api"], ["search"], ["store"],
              ["importer", "reader", "watch"], ["document"], ["query"]]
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


def exercise(folder):
    path = folder / "search" / "search.go"
    end = "\t}\n\treturn sum\n"
    text = replaced(path, end, "\t}\n\tif hasOne(match.Title, words) {\n\t\tsum *= 2\n\t}\n\treturn sum\n")
    check("a title counts double, and all tests pass", 0, systems.make(run, folder, "test").returncode)
    service = Service(folder)
    try:
        check("river afterwards", ["Beer garden by the river", "Bank"], service.titles("river"))
    finally:
        service.stop()
    path.write_text(text, encoding="utf-8")

    # Part D: the answer of the model, put in as it came
    answer = (folder / "parts" / "from-ai" / "title-counts-double.md").read_text(encoding="utf-8").split("```go\n")[1].split("```")[0]
    ours = text[text.index("// score adds up"):text.index("// excerpt returns")]
    replaced(path, ours, answer + "\n")
    check("the answer of the model, and all tests pass", 0, systems.make(run, folder, "test").returncode)
    service = Service(folder)
    try:
        check("river with the answer of the model", ["Beer garden by the river", "Bank"], service.titles("river"))
    finally:
        service.stop()
    path.write_text(text, encoding="utf-8")

    path = folder / "cmd" / "aimeed" / "main.go"
    text = replaced(path, "\t\td.Index()\n", "")
    check("without Index, it still compiles", 0, systems.make(run, folder).returncode)
    result = run(folder, "bin/aimeed", AIMEE_NOTES="collection", AIMEE_PORT="0", AIMEE_DB="other.db")
    check("without Index, it stops", (2, True), (result.returncode, bool(re.search(
        r"panic: store: document \S+ is read and not indexed", result.stderr))))
    path.write_text(text, encoding="utf-8")

    path = folder / "web" / "pages.go"
    text = replaced(path, "\thits, err := search.Find(", '\ts.store.db.QueryRow("SELECT count(*) FROM documents")\n\thits, err := search.Find(')
    result = run(folder, "go", "build", "./web")
    check("web cannot reach the database", (True, True), (result.returncode != 0, "unexported field db" in result.stderr))
    path.write_text(text, encoding="utf-8")


def parts(folder):
    here = folder / "parts"
    check("price.py", "Three tickets: 25.50\nThree tickets: 0.24\n", run(here, sys.executable, "price.py").stdout)
    check("tray.py", "Filed: Valve\nFiled: Bin day\n", run(here, sys.executable, "tray.py").stdout)
    four = "Filed: Ladder\nFiled: Valve\nFiled: Hedge\nFiled: Bin day\n"
    check("tray.py without assert", four, run(here, sys.executable, "-O", "tray.py").stdout)
    check("tray_fixed.py", (four, four), (run(here, sys.executable, "tray_fixed.py").stdout, run(here, sys.executable, "-O", "tray_fixed.py").stdout))
    result = run(here, "rustc", "--edition", "2024", "price.rs")
    check("price.rs is refused", (True, True), (result.returncode != 0, "E0616" in result.stderr))
    check("states.rs", 0, run(here, "rustc", "--edition", "2024", "states.rs").returncode)
    result = run(here, "./states").stdout.splitlines()
    check("states", ("states.rs: 154 words", True), (result[0], result[1].startswith("missing.txt: failed, ")))
    text = replaced(here / "states.rs", "Failed { name, reason: error.to_string() }", "Failed { name }")
    result = run(here, "rustc", "--edition", "2024", "states.rs")
    check("failed without a reason is refused", (True, True), (result.returncode != 0, "E0063" in result.stderr))
    (here / "states.rs").write_text(text, encoding="utf-8")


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
    exercise(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
