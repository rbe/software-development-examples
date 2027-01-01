"""With the folder `collection` beside the programs: `make`, then `make test` and `make race`; the service: `AIMEE_NOTES=collection bin/aimeed`, then <http://127.0.0.1:8080>"""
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


def aimee(folder):
    check("make", 0, systems.make(run, folder).returncode)
    if not systems.WINDOWS:
        check("a second make does nothing", True, systems.nothing_to_do(run(folder, "make").stdout))
    tests = systems.make(run, folder, "test")
    check("make test", (0, "50 passed, 3 xfailed"), (tests.returncode, tests.stdout.splitlines()[-1].split(" in ")[0]))
    check("make race", 0, systems.make(run, folder, "race").returncode)
    check("neighbor.go is in order", 0, run(folder, "go", "vet", "trials/neighbor.go").returncode)
    if shutil.which("node"):
        check("search.js is in order", 0, run(folder, "node", "--check", "web/static/search.js").returncode)


def ask(host, method, path, form=None, **headers):
    connection = HTTPConnection(host, timeout=10)
    body = None
    if form is not None:
        body = urlencode(form)
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    connection.request(method, path, body, headers)
    answer = connection.getresponse()
    text = answer.read().decode()
    connection.close()
    return answer, text


def the_service(folder):
    env = {**os.environ, "AIMEE_NOTES": "collection", "AIMEE_PORT": "0"}
    process = systems.start(folder, "bin/aimeed", env=env, stdout=subprocess.PIPE, encoding="utf-8")
    try:
        line = ""
        while not line.startswith("Listening on "):
            line = process.stdout.readline()
            if line == "":
                raise RuntimeError("aimeed ended at the start")
        host = line.split("//")[1].strip()

        _, text = ask(host, "GET", "/?q=" + quote("terrace and not winter"))
        check("the page", ("Notes found: 2", ["Terrace boards", "Café on the roof"]),
              (re.search(r'role="status">([^<]*)<', text)[1], re.findall(r'<a href="/note/[^"]+">([^<]+)</a>', text)))
        answer, text = ask(host, "GET", "/search?q=" + quote("terrace and not winter"), Origin="http://127.0.0.1:8081")
        check("the interface", ["Terrace boards", "Café on the roof"], [hit["title"] for hit in json.loads(text)["hits"]])
        check("no permission for a foreign page", None, answer.headers["Access-Control-Allow-Origin"])
        check("nor for a question in advance", 405, ask(host, "OPTIONS", "/notes", Origin="http://127.0.0.1:8081")[0].status)
        check("another host", 421, ask(host, "GET", "/", Host="evil.example")[0].status)

        note = {"title": "Attack", "text": '<script>alert("I am in")</script>'}
        check("a form from elsewhere", 403, ask(host, "POST", "/new", note, **{"Sec-Fetch-Site": "same-site"})[0].status)
        check("an empty title", 400, ask(host, "POST", "/new", {"title": "", "text": "x"})[0].status)
        answer, _ = ask(host, "POST", "/new", note)
        check("303 after a form", 303, answer.status)
        _, text = ask(host, "GET", answer.headers["Location"])
        check("a script in a note", True, "&lt;script&gt;alert(&#34;I am in&#34;)&lt;/script&gt;" in text)

        client = run(folder, sys.executable, "clients/ask.py", "beer", AIMEE_SERVICE=f"http://{host}")
        check("ask.py", (0, True), (client.returncode, client.stdout.startswith("Beer garden by the river: ")))
    finally:
        systems.stop(process)
        rest = process.communicate(timeout=15)[0]
    check("it stops cleanly", True, rest.endswith("Stopped.\n"))


def without(folder):
    """Each protection is taken away once, and a test has to notice it."""
    for name, old, new, test in (
        ("web.go", "http.NewCrossOriginProtection().Handler(mux)", "mux", "TestGuards"),
        ("web.go", "r.Host != s.host", "false", "TestGuards"),
        ("web.go", '"html/template"', '"text/template"', "TestNewNote"),
        ("pages.go", "n > maxTitle", "n > 1000", "TestNewNote"),
    ):
        source = folder / "web" / name
        text = source.read_text(encoding="utf-8")
        check(f"{old} occurs once", 1, text.count(old))
        source.write_text(text.replace(old, new), encoding="utf-8")
        result = run(folder, "go", "test", "-run", test, "./web")
        check(f"without {old}", (True, True), (result.returncode != 0, f"--- FAIL: {test}" in result.stdout))
        source.write_text(text, encoding="utf-8")


def by_hand(folder):
    """The first page, as the reader builds it: only the page, web.go and the test."""
    (folder / "web").rename(folder / "web-complete")
    shutil.copytree(folder / "by-hand", folder / "web")
    shutil.copy(folder / "web-complete" / "note_test.go", folder / "web")
    check("the first page by hand", 0, run(folder, "go", "test", "./web").returncode)
    check("aimeed with the first page", 0, run(folder, "go", "build", "-o", "bin/", "./cmd/aimeed").returncode)
    source = folder / "web" / "web.go"
    text = source.read_text(encoding="utf-8")
    source.write_text(text.replace("errors.Is(err, fs.ErrNotExist)", "errors.Is(err, fs.ErrExist)"), encoding="utf-8")
    check("without the 404, the test is red", 1, run(folder, "go", "test", "./web").returncode)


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
    aimee(folder)
    the_service(folder)
    without(folder)
    by_hand(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
