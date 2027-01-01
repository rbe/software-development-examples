"""With the folder `collection` beside the programs: `make`, then `make test` and `make race`; a user: `bin/aimeed user noor`; the service: `AIMEE_NOTES=collection bin/aimeed`, then <http://127.0.0.1:8080>"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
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
    check("make test", (0, "50 passed, 3 xfailed"), (tests.returncode, tests.stdout.splitlines()[-1].split(" in ")[0]))
    check("make race", 0, systems.make(run, folder, "race").returncode)
    for name in ("practice", "stranger"):
        check(f"{name}.go is in order", 0, run(folder, "go", "vet", f"trials/{name}.go").returncode)
    if shutil.which("node"):
        check("search.js is in order", 0, run(folder, "node", "--check", "web/static/search.js").returncode)


class Service:
    """aimeed on a free port, and a very small browser."""

    def __init__(self, folder):
        env = {**os.environ, "AIMEE_NOTES": "collection", "AIMEE_PORT": "0"}
        self.process = systems.start(folder, "bin/aimeed", env=env, stdout=subprocess.PIPE, encoding="utf-8")
        line = ""
        while not line.startswith("Listening on "):
            line = self.process.stdout.readline()
            if line == "":
                raise RuntimeError("aimeed ended at the start")
        self.host = line.split("//")[1].strip()
        self.cookies = {}

    def ask(self, method, path, form=None, **headers):
        connection = HTTPConnection(self.host, timeout=10)
        if self.cookies:
            headers["Cookie"] = "; ".join(f"{name}={value}" for name, value in self.cookies.items())
        body = None
        if form is not None:
            body = urlencode(form)
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        connection.request(method, path, body, headers)
        answer = connection.getresponse()
        text = answer.read().decode()
        for cookie in answer.headers.get_all("Set-Cookie") or []:
            name, value = re.match(r"([^=]+)=([^;]*)", cookie).groups()
            self.cookies[name] = value
        connection.close()
        return answer, text


def the_service(folder):
    short = run(folder, "bin/aimeed", "user", "noor", typed="tulip\n")
    check("a short password", (1, "the password has only 5 characters\n"), (short.returncode, short.stderr))
    user = run(folder, "bin/aimeed", "user", "noor", typed=PASSWORD + "\n")
    check("a user", (0, True), (user.returncode, user.stdout.endswith("noor can log in now.\n")))

    service = Service(folder)
    try:
        answer, _ = service.ask("GET", "/")
        check("no page without login", (303, "/login"), (answer.status, answer.headers["Location"]))
        answer, text = service.ask("GET", "/search?q=beer")
        check("no answer without login", (401, '{"error":"log in first"}\n'), (answer.status, text))
        check("another host", 421, service.ask("GET", "/login", Host="evil.example")[0].status)

        answer, _ = service.ask("POST", "/login", {"name": "noor", "password": PASSWORD})
        cookies = answer.headers.get_all("Set-Cookie")
        check("the login", (303, 2), (answer.status, len(cookies)))
        check("the cookie", True, bool(re.fullmatch(
            r"session=[A-Z2-7]{26,}; Path=/; Max-Age=604800; HttpOnly; SameSite=Lax", cookies[0])))
        _, text = service.ask("GET", "/search?q=" + quote("terrace and not winter"))
        check("the interface", ["Terrace boards", "Café on the roof"], [hit["title"] for hit in json.loads(text)["hits"]])
        _, text = service.ask("GET", "/?q=" + quote("terrace and not winter"))
        check("the page", ("Notes found: 2", ["Terrace boards", "Café on the roof"]),
              (re.search(r'role="status">([^<]*)<', text)[1], re.findall(r'<a href="/note/[^"]+">([^<]+)</a>', text)))

        note = {"title": "Attack", "text": '<script>alert("I am in")</script>'}
        answer, _ = service.ask("POST", "/new", note, **{"Sec-Fetch-Site": "cross-site"})
        check("a form from elsewhere", 403, answer.status)
        answer, _ = service.ask("POST", "/new", note, **{"Sec-Fetch-Site": "same-origin"})
        _, text = service.ask("GET", answer.headers["Location"])
        check("a script in a note", True, "&lt;script&gt;alert(&#34;I am in&#34;)&lt;/script&gt;" in text)

        client = run(folder, sys.executable, "clients/ask.py", "beer", AIMEE_SERVICE=f"http://{service.host}")
        check("ask.py without login", (1, True), (client.returncode, client.stderr.startswith("Aimee refuses, status 401")))
        client = run(folder, sys.executable, "clients/ask.py", "beer", AIMEE_SERVICE=f"http://{service.host}",
                     AIMEE_SESSION=service.cookies["session"])
        check("ask.py with login", (0, True), (client.returncode, client.stdout.startswith("Beer garden by the river: ")))

        known, service.cookies = service.cookies, {}
        guesses = [service.ask("POST", "/login", {"name": "noor", "password": "tulip"})[0].status for _ in range(6)]
        check("six guesses", [401] * 5 + [429], guesses)
        service.cookies = {"device": known["device"]}
        answer, _ = service.ask("POST", "/login", {"name": "noor", "password": PASSWORD})
        check("the owner's browser", (303, "/"), (answer.status, answer.headers["Location"]))
    finally:
        systems.stop(service.process)
        rest = service.process.communicate(timeout=15)[0]
    check("it stops cleanly", True, rest.endswith("Stopped.\n"))


def without(folder):
    """Each protection is taken away once, and a test has to notice it."""
    for name, old, new, test in (
        ("web.go", "http.NewCrossOriginProtection().Handler(mux)", "mux", "TestGuards"),
        ("web.go", "r.Host != s.host", "false", "TestGuards"),
        ("web.go", '"html/template"', '"text/template"', "TestForeignCodeIsOnlyText"),
        ("login.go", "s.attempts.take(who); wait > 0", "s.attempts.take(who); wait < 0", "TestOwnerIsNotLockedOut"),
        ("other.go", "proof.Nonce != nonce", "false", "TestSpoiledProofs"),
    ):
        source = folder / "web" / name
        text = source.read_text(encoding="utf-8")
        check(f"{old} occurs once", 1, text.count(old))
        source.write_text(text.replace(old, new), encoding="utf-8")
        result = run(folder, "go", "test", "-run", test, "./web")
        check(f"without {old}", (True, True), (result.returncode != 0, f"--- FAIL: {test}" in result.stdout))
        source.write_text(text, encoding="utf-8")


def stranger(folder):
    run(folder, "go", "build", "-o", "bin/", "trials/stranger.go")
    process = systems.start(folder, "bin/stranger", stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                connection = HTTPConnection("127.0.0.1", 8082, timeout=5)
                connection.request("GET", "/echo?q=" + quote("<script>alert(1)</script>"))
                check("the careless page", "<h1>You searched for <script>alert(1)</script></h1>", connection.getresponse().read().decode())
                break
            except ConnectionError:
                time.sleep(0.1)
        else:
            check("the careless page", "an answer", "none")
    finally:
        systems.stop(process)
        process.wait()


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
    stranger(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
