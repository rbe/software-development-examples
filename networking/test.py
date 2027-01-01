"""With the folder `collection` beside the programs: `make`, then `make test`; the service: `AIMEE_NOTES=collection bin/aimeed`, and `python3 clients/ask.py terrace`"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unicodedata
from http.client import HTTPConnection
from importlib.util import find_spec
from pathlib import Path
from urllib.parse import quote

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


def run(folder, *command, stdin=None, **more):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8", "no_proxy": "127.0.0.1,localhost", **more}
    return subprocess.run(systems.command(folder, command), cwd=folder, input=stdin, capture_output=True, encoding="utf-8", timeout=300, env=env)


def request(port, method, address, body=None, kind="application/json"):
    connection = HTTPConnection("127.0.0.1", port, timeout=10)
    connection.request(method, address, body, {"Content-Type": kind} if body is not None else {})
    answer = connection.getresponse()
    text = answer.read().decode()
    connection.close()
    return answer.status, text, answer.headers


def aimee(folder):
    check("make", 0, systems.make(run, folder).returncode)
    tests = systems.make(run, folder, "test")
    check("make test", (0, "50 passed, 3 xfailed"), (tests.returncode, tests.stdout.splitlines()[-1].split(" in ")[0]))
    check("make race", 0, systems.make(run, folder, "race").returncode)


def start(folder, notes, port):
    env = {**os.environ, "AIMEE_NOTES": str(notes), "AIMEE_INTERVAL": "50ms", "AIMEE_PORT": str(port)}
    service = systems.start(folder, "bin/aimeed", stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", env=env)
    lines = [service.stdout.readline().strip() for _ in range(3)]
    return service, lines


def the_service(folder):
    notes = folder / "watched"
    shutil.copytree(folder / "collection", notes)
    service, lines = start(folder, notes, 0)
    port = int(lines[2].rsplit(":", 1)[1])
    check("it listens on the loopback", ("Listening on http://127.0.0.1", f"Watching {notes}: 40 notes"), (lines[2].rsplit(":", 1)[0], lines[0]))

    status, text, headers = request(port, "GET", "/search?q=beer")
    beer = {"source": "2026-05-14-beer-garden.txt", "title": "Beer garden by the river", "score": 0.1476,
            "excerpt": "Sat outside under the chestnut trees until ten. The food takes long, the view makes up for it. Cash only."}
    check("a search", (200, "application/json", {"query": "beer", "hits": [beer]}), (status, headers["Content-Type"], json.loads(text)))
    for query in ("terrace", "terrace not winter", "ladder", "garden or river"):
        python = run(folder, sys.executable, "aimee.py", "--notes", "watched", "search", query).stdout.splitlines()[:-1]
        found = [hit["source"] for hit in json.loads(request(port, "GET", "/search?q=" + quote(query))[1])["hits"]]
        check(f"the same order as aimee.py: {query}", [line.split(":")[0] for line in python], found)
    check("a mistake in the query", (400, '{"error":"expected a word or a date, found \\"and\\"","position":10}\n'), request(port, "GET", "/search?q=beer+and+and")[:2])
    check("one note", "Beer garden by the river", json.loads(request(port, "GET", "/notes/2026-05-14-beer-garden.txt")[1])["title"])
    check("no way out of the folder", 404, request(port, "GET", "/notes/..%2F..%2Fetc%2Fpasswd")[0])
    check("the wrong method", (405, "GET, HEAD"), (lambda a: (a[0], a[2]["Allow"]))(request(port, "DELETE", "/notes/a.txt")))

    note = json.dumps({"title": "Zebra", "text": "It stands on the ladder."})
    first, second = request(port, "POST", "/notes", note), request(port, "POST", "/notes", note)
    names = [json.loads(answer[1])["name"] for answer in (first, second)]
    check("two notes with one title", (201, 201, True, True), (first[0], second[0], names[0].endswith("-zebra.txt"), names[1].endswith("-zebra-2.txt")))
    check("the new note is found at once", 2, len(json.loads(request(port, "GET", "/search?q=zebra")[1])["hits"]))
    check("its address", 200, request(port, "GET", first[2]["Location"])[0])
    check("the file", "Zebra\n\nIt stands on the ladder.\n", (notes / names[0]).read_text(encoding="utf-8"))
    check("a form", 415, request(port, "POST", "/notes", "title=Zebra", "application/x-www-form-urlencoded")[0])
    check("too large", 413, request(port, "POST", "/notes", json.dumps({"title": "a", "text": "a" * 70000}))[0])

    taken = run(folder, "bin/aimeed", AIMEE_NOTES=str(notes), AIMEE_PORT=str(port))
    check("the port is taken", (1, True), (taken.returncode, systems.PORT_TAKEN in taken.stderr))
    silent = socket.create_connection(("127.0.0.1", port), timeout=20)
    check("a silent client is dropped", b"", silent.recv(100))
    clients(folder, f"http://127.0.0.1:{port}")
    if systems.WINDOWS:
        print("left out: the certificates, because the chapter makes them with a script for the shell")
    elif shutil.which("openssl"):
        tls(folder, port)
    systems.stop(service)
    rest, problems = service.communicate(timeout=10)
    check("it stops cleanly", (True, "", 0), (rest.endswith("Stopped.\n"), problems, service.returncode))


def clients(folder, address):
    answer = run(folder, sys.executable, "clients/ask.py", "terrace", "not", "winter", AIMEE_SERVICE=address)
    check("ask.py", ["Terrace boards", "Café on the roof"], [line.split(":")[0] for line in answer.stdout.splitlines()])
    refused = run(folder, sys.executable, "clients/ask.py", "beer", "and", "and", AIMEE_SERVICE=address)
    check("ask.py, a mistake", (1, True), (refused.returncode, refused.stderr.startswith("Aimee refuses, status 400")))


def bad_days(folder):
    built = run(folder / "clients" / "show", "cargo", "build", "--locked")
    check("show is built", 0, built.returncode)
    expected = {  # what ask.py, show and titles say
        "extra": ("Beer garden by the river: Cash only.", "0.148 Beer garden by the river (2026-05-14-beer-garden.txt)", '"Beer garden by the river" (2026-05-14-beer-garden.txt)'),
        "renamed": ("I do not understand the answer: KeyError('title')", "missing field `title`", '"" (2026-05-14-beer-garden.txt)'),
        "half": ("No complete answer within 3 seconds.", None, None),
        "silent": ("No complete answer within 3 seconds.", None, None),
    }
    for mood, texts in expected.items():
        moody = systems.start(folder, sys.executable, "trials/moody.py", mood, stdout=subprocess.PIPE, encoding="utf-8")
        moody.stdout.readline()
        ask = run(folder, sys.executable, "clients/ask.py", "beer", AIMEE_SERVICE="http://127.0.0.1:8081")
        check(f"{mood}: ask.py", texts[0], (ask.stdout + ask.stderr).strip())
        if texts[1]:
            answer = request(8081, "GET", "/search?q=beer")[1]
            show = run(folder, "clients/show/target/debug/show", stdin=answer)
            check(f"{mood}: show", True, texts[1] in show.stdout + show.stderr)
            check(f"{mood}: titles", texts[2], run(folder, "go", "run", "trials/titles.go", stdin=answer).stdout.strip())
        moody.kill()
        moody.communicate()


def tls(folder, port):
    # front.go names port 8080, so this service gets the port of the test.
    source = folder / "trials" / "front.go"
    source.write_text(source.read_text(encoding="utf-8").replace(":8080", f":{port}"), encoding="utf-8")
    run(folder, "go", "build", "-o", "bin/", "trials/front.go")
    past = ("-not_before", "20260101000000Z", "-not_after", "20260201000000Z")
    for options, wanted in (((), "Beer garden by the river: Sat outside"), (past, "certificate has expired")):
        made = run(folder, "sh", "trials/certificates.sh", *options)
        check("the certificates", 0, made.returncode)
        front = systems.start(folder, "bin/front", stderr=subprocess.DEVNULL)
        while subprocess.run([sys.executable, "-c", "import socket; socket.create_connection(('127.0.0.1', 8443), 1)"], capture_output=True).returncode:
            time.sleep(0.1)
        stranger = run(folder, sys.executable, "clients/ask.py", "beer", AIMEE_SERVICE="https://localhost:8443")
        check("an unknown authority", True, "certificate verify failed" in stranger.stderr)
        answer = run(folder, sys.executable, "clients/ask.py", "beer", AIMEE_SERVICE="https://localhost:8443", SSL_CERT_FILE="ca.pem")
        check(f"with the authority: {wanted}", True, wanted in answer.stdout + answer.stderr)
        front.kill()
        front.wait()


if unicodedata.unidata_version != "16.0.0":
    print("This test needs a Python with the tables of Unicode 16, as the Rust library has them, such as Python 3.14.")
    sys.exit(77)
if None in (*map(shutil.which, systems.TOOLS), find_spec("pytest")):
    print("This test needs Go, Rust with Cargo, make, a C compiler and pytest.")
    sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary) / "aimee"
    shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("__pycache__", "bin", "target", "big", "collection"))
    shutil.copytree(COLLECTION, folder / "collection")
    for project in ("splitter", "clients/show"):
        fetched = run(folder / project, "cargo", "fetch", "--locked")
        if fetched.returncode != 0:
            print("This test needs libraries from crates.io, and cargo could not fetch them:", fetched.stderr, sep="\n")
            sys.exit(77)
    aimee(folder)
    the_service(folder)
    bad_days(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
