"""`make`, then `make test` and `make race`; make users with `bin/aimeed user juna`, then `AIMEE_OWNER=juna bin/aimeed`; the small programs: `go run parts/certificate.go`, `cargo run --manifest-path parts/sign/Cargo.toml -- new juna`, `python3 parts/backup.py new secrets/backup.key` with the library `cryptography`"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from http.client import HTTPConnection
from importlib.util import find_spec
from pathlib import Path
from urllib.parse import urlencode

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
# What differs between the systems: beside this folder in the examples repository, in tools/examples in the book.
sys.path.append(str(next(HERE / up for up in ("..", "../../../tools/examples") if (HERE / up / "systems.py").is_file())))
import systems
JUNA = "correct horse battery staple"
TILDA = "tilda sails when it rains"
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, typed=None, **more):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8", **more}
    return subprocess.run(systems.command(folder, command), cwd=folder, input=typed, capture_output=True, encoding="utf-8", timeout=900, env=env)


class Program:
    """A program that runs until stop, from the line that says that it is ready."""

    def __init__(self, folder, ready, *command, **more):
        self.process = systems.start(folder, *command, env={**os.environ, **more},
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
        self.start = ""
        while ready not in self.start:
            line = self.process.stdout.readline()
            if line == "":
                raise RuntimeError(f"{command} ended at the start:\n{self.start}")
            self.start += line

    def stop(self):
        systems.stop(self.process)
        return self.process.communicate(timeout=15)[0]


class Browser:
    """One user who is logged in to an aimeed that runs."""

    def __init__(self, service, name, password):
        self.host = service.start.split("//")[-1].strip()
        self.cookie = ""
        answer = self.ask("POST", "/login", urlencode({"name": name, "password": password}), "application/x-www-form-urlencoded")[2]
        self.cookie = answer.headers.get_all("Set-Cookie")[0].split(";")[0]

    def ask(self, method, path, body=None, kind="application/json"):
        connection = HTTPConnection(self.host, timeout=10)
        connection.request(method, path, body, {"Content-Type": kind, "Cookie": self.cookie})
        answer = connection.getresponse()
        return answer.status, answer.read().decode(), answer


def replace(path, old, new):
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise RuntimeError(f"{path} must contain this exactly once: {old}")
    path.write_text(text.replace(old, new), encoding="utf-8")


def aimee(folder):
    check("make", 0, systems.make(run, folder).returncode)
    tests = systems.make(run, folder, "test")
    check("make test", (0, "51 passed, 3 xfailed"), (tests.returncode, tests.stdout.splitlines()[-1].split(" in ")[0]))
    check("make race", 0, systems.make(run, folder, "race").returncode)


def threats(folder):
    """Every test that docs/threats.md names exists."""
    named = set(re.findall(r"`(Test\w+)`", (folder / "docs/threats.md").read_text(encoding="utf-8")))
    written = set()
    for path in folder.rglob("*_test.go"):
        written |= set(re.findall(r"^func (Test\w+)\(", path.read_text(encoding="utf-8"), re.MULTILINE))
    check("the tests in docs/threats.md", (True, set()), (len(named) > 10, named - written))


def start(folder, **more):
    return Program(folder, "Listening on ", folder / "bin" / "aimeed", AIMEE_NOTES="collection", AIMEE_PORT="0", **more)


def users(folder):
    nobody = run(folder, "bin/aimeed", AIMEE_NOTES="collection", AIMEE_PORT="0")
    check("no user, no start", (1, True), (nobody.returncode, "make a user first" in nobody.stderr))
    known = run(folder, "bin/aimeed", "user", "tilda", typed="passwordpassword\n")
    check("a known password", (1, "this password is on a list that attackers try first\n"), (known.returncode, known.stderr))
    for name, password in (("juna", JUNA), ("tilda", TILDA)):
        check(f"user {name}", 0, run(folder, "bin/aimeed", "user", name, typed=password + "\n").returncode)
    if not systems.WINDOWS:  # there, the folder of the user protects it
        check("the database is private", 0o600, (folder / "aimee.db").stat().st_mode & 0o777)
    guess = run(folder, "bin/aimeed", AIMEE_NOTES="collection", AIMEE_PORT="0")
    check("two users, and nobody says whose folder", (1, True), (guess.returncode, "AIMEE_OWNER must say" in guess.stderr))


def party(folder):
    (folder / "private.txt").write_text("Gate code\n", encoding="utf-8")
    (folder / "collection" / "boat.txt").symlink_to("../private.txt")
    service = start(folder, AIMEE_OWNER="juna")
    try:
        check("the owner of the folder", True, "They belong to juna\n" in service.start)
        check("a link out of the folder", True, "Skipped: openat boat.txt: path escapes from parent\n" in service.start)
        juna, tilda = Browser(service, "juna", JUNA), Browser(service, "tilda", TILDA)
        name = json.loads(juna.ask("POST", "/notes", '{"title":"Party for Tilda","text":"Not a word to Tilda!"}')[1])["name"]
        check("tilda searches", '{"query":"tilda","hits":[]}\n', tilda.ask("GET", "/search?q=tilda")[1])
        check("tilda opens it", (404, '{"error":"there is no note with this name"}\n'), tilda.ask("GET", "/notes/" + name)[:2])
        check("tilda deletes it", 404, tilda.ask("POST", f"/note/{name}/delete")[0])
        check("juna reads it", True, "Not a word" in juna.ask("GET", "/notes/" + name)[1])
        check("tilda has the same name", name, json.loads(tilda.ask("POST", "/notes", '{"title":"Party for Tilda"}')[1])["name"])
        check("the collection is juna's", (1, 0), tuple(len(json.loads(who.ask("GET", "/search?q=chestnut")[1])["hits"]) for who in (juna, tilda)))
    finally:
        service.stop()
        (folder / "collection" / "boat.txt").unlink()


def one_letter(folder):
    """The contract notices a number that includes the notes of others."""
    path = folder / "store" / "sqlite" / "search.go"
    replace(path, "WHERE word = ? AND owner = ?", "WHERE word = ? AND owner >= ?")
    result = run(folder, "go", "test", "./store/sqlite")
    check("numbers of others", (1, True), (result.returncode, "FAIL: TestContract/others_change_nothing" in result.stdout))
    replace(path, "WHERE word = ? AND owner >= ?", "WHERE word = ? AND owner = ?")


def export(folder):
    """The exercise: a door that asks the visitor whose notes it should show, and its repair."""
    route = folder / "web" / "web.go"
    replace(route, '	programs := api.New(aimee)\n', '''	mux.Handle("GET /export", s.members(func(w http.ResponseWriter, r *http.Request, _ login.User) {
		export.Export(aimee)(w, r)
	}, toLogin))

	programs := api.New(aimee)
''')
    replace(route, '	"example.org/aimee/login"\n', '	"example.org/aimee/login"\n	"example.org/aimee/parts/export"\n')
    check("make with /export", 0, systems.make(run, folder).returncode)
    service = start(folder, AIMEE_OWNER="juna")
    try:
        check("/export gives everything away", True, "Not a word" in Browser(service, "tilda", TILDA).ask("GET", "/export?owner=1&q=party")[1])
    finally:
        service.stop()
    # The repair: the owner comes from the login.
    replace(route, "r *http.Request, _ login.User", "r *http.Request, user login.User")
    replace(route, "export.Export(aimee)(w, r)", "export.Export(aimee, core.Owner(user.ID))(w, r)")
    door = folder / "parts" / "export" / "export.go"
    text = door.read_text(encoding="utf-8")
    begin, end = text.index("		number, err :="), text.index("		hits, err :=")
    door.write_text((text[:begin] + text[end:]).replace("Export(aimee *core.Aimee)", "Export(aimee *core.Aimee, owner core.Owner)").replace('	"strconv"\n', ""), encoding="utf-8")
    check("make with the repair", (0, ""), (systems.make(run, folder).returncode, run(folder, "go", "vet", "./parts/export").stderr))
    service = start(folder, AIMEE_OWNER="juna")
    try:
        juna, tilda = Browser(service, "juna", JUNA), Browser(service, "tilda", TILDA)
        check("/export after the repair", False, "Not a word" in tilda.ask("GET", "/export?owner=1&q=party")[1])
        check("/export for the owner", True, "Not a word" in juna.ask("GET", "/export?q=party")[1])
    finally:
        service.stop()


def environment(pid):
    """What the system tells us about the environment of our own process."""
    if systems.MACOS:
        return subprocess.run(["ps", "-E", "-ww", "-o", "command=", "-p", str(pid)], capture_output=True, encoding="utf-8").stdout
    return Path(f"/proc/{pid}/environ").read_text()


def secrets(folder):
    (folder / "secrets").mkdir()
    key = "practice key, only for this book"
    (folder / "secrets" / "sync.key").write_text(key + "\n", encoding="utf-8")
    (folder / "device").mkdir()
    if systems.WINDOWS:
        print("left out: the environment of another process, which Windows shows only to special programs")
        return
    for more, visible in (({"AIMEE_SYNC_KEY": key}, True), ({"AIMEE_SYNC_KEY_FILE": "secrets/sync.key"}, False)):
        service = Program(folder, "Waiting on", folder / "bin" / "aimee-sync", "serve", AIMEE_NOTES="device", AIMEE_DEVICE="one", AIMEE_SYNC_PORT="0", **more)
        try:
            check(f"the key in the environment: {visible}", visible, key in environment(service.process.pid))
        finally:
            service.stop()


def signature(folder):
    built = run(folder, "cargo", "build", "--locked", "--manifest-path", "parts/sign/Cargo.toml")
    check("sign builds", 0, built.returncode)
    sign = folder / "parts" / "sign" / "target" / "debug" / "sign"
    letter = folder / "letter.txt"
    letter.write_text("Version 7 is out.\n", encoding="utf-8")
    check("keys and signature", [0, 0, 0], [run(folder, sign, *words).returncode for words in (("new", "juna"), ("new", "tilda"), ("sign", letter, "juna"))])
    if not systems.WINDOWS:
        check("the private key", 0o600, (folder / "juna.key").stat().st_mode & 0o777)
    check("the right signature", True, run(folder, sign, "check", letter, "juna").stdout.endswith("signed by juna, unchanged\n"))
    check("another key", 1, run(folder, sign, "check", letter, "tilda").returncode)
    content = bytearray(letter.read_bytes())
    content[8] ^= 1
    letter.write_bytes(content)
    check("one byte", 1, run(folder, sign, "check", letter, "juna").returncode)


def certificates(folder):
    lines = run(folder, "go", "run", "parts/certificate.go").stdout.splitlines()
    ends = ["valid", "not aimee.example", "", "unknown authority", "valid"]
    check("certificates", [True] * 5, [line.endswith(end) for line, end in zip(lines, ends, strict=True)])
    check("after its end", True, "expired" in lines[2])


def backup(folder, python):
    tool = [python, "parts/backup.py"]
    check("sqlite3 copies", 0, run(folder, "sqlite3", "aimee.db", ".backup copy.db").returncode)
    check("a new key", 0, run(folder, *tool, "new", "secrets/backup.key").returncode)
    check("lock", 0, run(folder, *tool, "lock", "copy.db", "secrets/backup.key").returncode)
    readable = [b"Not a word" in (folder / name).read_bytes() for name in ("copy.db", "copy.db.locked")]
    check("readable, before and after", [True, False], readable)
    check("open", 0, run(folder, *tool, "open", "copy.db.locked", "secrets/backup.key").returncode)
    check("the same as before", True, (folder / "copy.db").read_bytes() == (folder / "copy.db.opened").read_bytes())
    run(folder, *tool, "new", "secrets/other.key")
    wrong = run(folder, *tool, "open", "copy.db.locked", "secrets/other.key")
    check("another key", (1, "copy.db.locked: wrong key, or changed\n"), (wrong.returncode, wrong.stderr))


def main():
    missing = [tool for tool in (*systems.TOOLS, "sqlite3") if shutil.which(tool) is None]
    missing += [name for name in ("pytest", "venv") if find_spec(name) is None]
    if missing:
        print("Missing:", ", ".join(missing))
        sys.exit(77)
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary) / "aimee"
        shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("bin", "target", "__pycache__", "*.db*"))
        shutil.copytree(COLLECTION, folder / "collection")
        venv = Path(temporary) / "venv"
        scripts = venv / ("Scripts" if systems.WINDOWS else "bin")
        library = run(temporary, sys.executable, "-m", "venv", venv).returncode or run(temporary, scripts / "pip", "install", "cryptography").returncode
        if library:
            print("Missing: the library cryptography, from PyPI")
            sys.exit(77)
        aimee(folder)
        threats(folder)
        users(folder)
        party(folder)
        one_letter(folder)
        secrets(folder)
        signature(folder)
        certificates(folder)
        backup(folder, scripts / "python")
        export(folder)
    print(f"{len(failures)} failed" if failures else "All as expected.")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
