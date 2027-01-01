"""With the folder `collection` beside the programs: `make`, then `make test` and `bin/aimee-import notes samples/minutes.pdf`; in `choice/tabula`: `go run . ../../samples/letter.pdf`; in `legacy`: `gcc -std=gnu89 -o nights nights.c`"""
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
    layers = [["cmd/aimeed", "cmd/aimee-query", "cmd/aimee-import", "cmd/aimee-sync"], ["web"], ["api"], ["store/sqlite", "store/memory"],
              ["importer", "reader", "watch"], ["login"], ["core"], ["document", "pdf"], ["query"], ["sync/folder", "sync/wire"], ["sync"]]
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


def pdf_files(folder):
    (folder / "notes").mkdir()
    result = run(folder, "bin/aimee-import", "notes", "samples/minutes.pdf", "samples/letter.pdf", "samples/scan.pdf", "samples/locked.pdf")
    check("the PDF files", ("minutes-of-the-autumn-meeting.txt\nletter-to-the-members.txt\n",
          "Not imported: scan.pdf: no text in it, perhaps a scan\nNot imported: locked.pdf: needs a password\n"), (result.stdout, result.stderr))
    text = (folder / "notes" / "letter-to-the-members.txt").read_text(encoding="utf-8")
    check("words stay words", True, "Größenwahn for coffee and the baffling question of the\nunofficial key." in text)
    found = run(folder, sys.executable, "aimee.py", "search", "lanterns").stdout
    check("the search finds the lanterns", "minutes-of-the-autumn-meeting.txt: Minutes of the autumn meeting\nFound: 1\n", found)
    text = replaced(folder / "importer" / "importer.go", '\t".pdf": PDF, // bytes, not text\n', "")
    systems.make(run, folder, "bin/aimee-import")
    result = run(folder, "bin/aimee-import", "notes", "samples/minutes.pdf")
    check("without the line in formats, no PDF", 'Not imported: minutes.pdf: no importer for ".pdf"\n', result.stderr)
    (folder / "importer" / "importer.go").write_text(text, encoding="utf-8")
    users = [path.relative_to(folder).as_posix() for path in folder.rglob("*.go") if "klippa-app" in path.read_text(encoding="utf-8")]
    check("only one package knows the library", ["pdf/pdf.go", "pdf/pdf_test.go"], sorted(users))
    text = replaced(folder / "pdf" / "pdf.go", "\t\tFSConfig: wazero.NewFSConfig(), // without this line it sees the whole disk\n", "")
    result = run(folder, "go", "test", "-run", "Fence", "./pdf")
    check("without the fence, the test fails", (1, True), (result.returncode, "the library can read" in result.stdout))
    (folder / "pdf" / "pdf.go").write_text(text, encoding="utf-8")


def tabula(folder):
    """The library that was not chosen glues words together, and one number is the reason."""
    here = folder / "choice" / "tabula"
    letter = "../../samples/letter.pdf"
    result = run(here, "go", "run", ".", letter)
    check("glued words", (True, True), ("TheofficeisopenonTuesdays." in result.stdout, "In November the bull is high" in result.stdout))
    source = Path(run(here, "go", "list", "-m", "-f", "{{.Dir}}", "github.com/tsawler/tabula").stdout.strip())
    shutil.copytree(source, folder / "tabula-copy", copy_function=shutil.copyfile)
    for path in (folder / "tabula-copy", *(folder / "tabula-copy").rglob("*")):
        path.chmod(0o755)
    replaced(folder / "tabula-copy" / "extractor.go", "gap > frag.FontSize*0.3 {", "gap > frag.FontSize*0.15 {")
    run(here, "go", "mod", "edit", "-replace", "github.com/tsawler/tabula=../../tabula-copy")
    result = run(here, "go", "run", ".", letter)
    check("with 0.15, the words are apart", True, "The office is open on Tuesdays." in result.stdout)


def legacy(folder):
    if shutil.which("gcc") is None:
        print("left out: the old program, because gcc is missing")
        return
    here = folder / "legacy"

    def record(program):
        return "".join(run(here, "./" + program, str(year)).stdout for year in range(100)).splitlines()

    check("the old program compiles by the old rules", 0, run(here, "gcc", "-std=gnu89", "-o", "nights", "nights.c").returncode)
    before = record("nights")
    check("the recording", (1738, ["16.01.26", "13.02.26", "20.02.26"]), (len(before), [day for day in before if day.endswith(".26")][:3]))
    check("nobody in the first week of November", [], [day for day in before if day[3:5] == "11" and day[:2] < "08"])

    replaced(here / "nights_new.c", "y < 127 ? 5 : 6", "5")
    check("the tidy version compiles", 0, run(here, "gcc", "-Wall", "-Wextra", "-Werror", "-o", "tidy", "nights_new.c").returncode)
    check("the tidy version does the same", True, record("tidy") == before)
    replaced(here / "nights_new.c", "int weekday = 5;", "int weekday = y < 127 ? 5 : 6;")
    run(here, "gcc", "-o", "new", "nights_new.c")
    after = record("new")
    changed = sorted({day[6:] for day in set(before) ^ set(after)})
    check("only the years from 2027 change", [str(year) for year in range(27, 70)], changed)
    run(here, "gcc", "-o", "ai", "nights_ai.c")
    check("the version of the AI has not one night in common", 0, len(set(record("ai")) & set(before)))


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
    for place, command in (("splitter", ("cargo", "fetch", "--locked")), (".", ("go", "mod", "download")), ("choice/tabula", ("go", "mod", "download"))):
        fetched = run(folder / place, *command)
        if fetched.returncode != 0:
            print("This test needs libraries from the network, and they could not be fetched:", fetched.stderr, sep="\n")
            sys.exit(77)
    aimee(folder)
    arrows(folder)
    the_service(folder)
    pdf_files(folder)
    tabula(folder)
    legacy(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
