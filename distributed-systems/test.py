"""`make`, then `make test` and `make race`; in two terminals, with the settings from the chapter: `bin/aimee-sync serve` and `bin/aimee-sync once http://127.0.0.1:8070`; the small programs: `python3 trials/jobs.py`, `python3 trials/kept.py`, `python3 trials/line.py 8071 127.0.0.1:8070 answer`, `python3 trials/inbox.py 8095`, `python3 trials/retry_ai.py URL NOTE` (needs `requests`), `rustc --edition 2024 clients/deliver.rs`, `python3 clients/peek.py NAME`"""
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
from urllib.parse import urlencode

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
# What differs between the systems: beside this folder in the examples repository, in tools/examples in the book.
sys.path.append(str(next(HERE / up for up in ("..", "../../../tools/examples") if (HERE / up / "systems.py").is_file())))
import systems
PASSWORD = "correct horse battery staple"
KEY = "practice key, only for this book"
ORGAN = "2026-10-02-organ.txt"
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, typed=None, **more):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8", "AIMEE_SYNC_KEY": KEY, **more}
    return subprocess.run(systems.command(folder, command), cwd=folder, input=typed, capture_output=True, encoding="utf-8", timeout=600, env=env)


class Program:
    """A program that runs until stop, from the line that says that it is ready."""

    def __init__(self, folder, ready, *command, **more):
        env = {**os.environ, "PYTHONUNBUFFERED": "1", "AIMEE_SYNC_KEY": KEY, **more}
        self.process = systems.start(folder, *command, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")
        self.start = ""
        while ready not in self.start:
            line = self.process.stdout.readline()
            if line == "":
                raise RuntimeError(f"{command} ended at the start:\n{self.start}")
            self.start += line

    def stop(self):
        systems.stop(self.process)
        return self.process.communicate(timeout=15)[0]


def listening(port):
    """Waits until a program takes connections. On macOS, Python's server first asks for the name of the computer, which can take seconds."""
    for _ in range(300):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
            return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"nobody listens on port {port}")


def serve(folder):
    return Program(folder, "Waiting on", folder / "bin" / "aimee-sync", "serve", AIMEE_NOTES="workshop", AIMEE_DEVICE="workshop", AIMEE_SYNC_PORT="8070")


def once(folder, device="train", port=8070):
    return run(folder, "bin/aimee-sync", "once", f"http://127.0.0.1:{port}", AIMEE_NOTES=device, AIMEE_DEVICE=device)


def aimee(folder):
    check("make", 0, systems.make(run, folder).returncode)
    tests = systems.make(run, folder, "test")
    check("make test", (0, "51 passed, 3 xfailed"), (tests.returncode, tests.stdout.splitlines()[-1].split(" in ")[0]))
    check("make race", 0, systems.make(run, folder, "race").returncode)
    for name in ("sync", "sync/folder", "sync/wire"):
        imports = run(folder, "go", "list", "-f", '{{join .Imports " "}}', "./" + name).stdout.split()
        own = {path for path in imports if path.startswith("example.org/")}
        check(f"{name} knows only sync", set() if name == "sync" else {"example.org/aimee/sync"}, own)
        check(f"{name} and HTTP", name == "sync/wire", "net/http" in imports)


def post_twice(folder):
    """The same POST /notes twice makes two notes."""
    run(folder, "bin/aimeed", "user", "noor", typed=PASSWORD + "\n")
    service = Program(folder, "Listening on ", folder / "bin" / "aimeed", AIMEE_NOTES="collection", AIMEE_PORT="0")
    try:
        host = service.start.split("//")[-1].strip()

        def ask(path, body, kind, cookie=""):
            connection = HTTPConnection(host, timeout=10)
            connection.request("POST", path, body, {"Content-Type": kind, "Cookie": cookie})
            answer = connection.getresponse()
            return answer, answer.read().decode()

        login = ask("/login", urlencode({"name": "noor", "password": PASSWORD}), "application/x-www-form-urlencoded")[0]
        cookie = login.headers.get_all("Set-Cookie")[0].split(";")[0]
        names = [json.loads(ask("/notes", '{"title":"Bellows","text":"The left one hisses."}', "application/json", cookie)[1])["name"][10:] for _ in range(2)]
        check("POST twice", ["-bellows.txt", "-bellows-2.txt"], names)
    finally:
        service.stop()


def write(folder, device, text, name=ORGAN):
    (folder / device / name).write_text(text, encoding="utf-8")


def notes(folder, device):
    return {path.name: path.read_text(encoding="utf-8") for path in (folder / device).glob("*.txt")}


def the_line(folder):
    """A lost request and a lost answer look the same to the train, and the next round repairs both."""
    for fault, arrived in (("request", False), ("answer", True)):
        write(folder, "train", f"Tuned, {fault}.\n")
        line = Program(folder, "", sys.executable, "trials/line.py", "8071", "127.0.0.1:8070", fault)
        listening(8071)
        try:
            result = once(folder, port=8071)
            check(f"{fault} lost: the error", (1, True), (result.returncode, result.stderr.endswith("EOF\n")))
            check(f"{fault} lost: has it arrived?", arrived, notes(folder, "workshop")[ORGAN] == f"Tuned, {fault}.\n")
            check(f"{fault} lost: the next round", f"fetched 0, delivered {0 if arrived else 1}, conflicts 0\n", once(folder, port=8071).stdout)
            check(f"{fault} lost: alike", notes(folder, "workshop"), notes(folder, "train"))
        finally:
            line.stop()


def devices(folder):
    (folder / "workshop").mkdir()
    (folder / "train").mkdir()
    write(folder, "workshop", "Organ, St. Anne\n\nTuned to 442 Hz.\n")
    workshop = serve(folder)
    try:
        check("first exchange", "fetched 1, delivered 0, conflicts 0\n", once(folder).stdout)
        check("again", "fetched 0, delivered 0, conflicts 0\n", once(folder).stdout)
        the_line(folder)
        peek = [sys.executable, "clients/peek.py", ORGAN]
        check("peek, fresh", True, run(folder, *peek).stdout.endswith("[fresh]\n"))
        write(folder, "workshop", "Organ, St. Anne\n\nTuned to 442 Hz.\n")
        check("peek, a copy that is out of date", True, "Tuned, answer.\n\n[copy, " in run(folder, *peek).stdout)
        check("peek without a copy", True, run(folder, *peek, "0").stdout.endswith("Tuned to 442 Hz.\n\n[fresh]\n"))
        once(folder)
    finally:
        workshop.stop()
    check("nobody answers", True, "[nobody answers; copy, " in run(folder, *peek, "0").stdout)
    result = once(folder)
    check("the workshop is gone", (1, True), (result.returncode, systems.REFUSED in result.stderr))

    write(folder, "workshop", "Organ, St. Anne\n\nTuned to 442 Hz. Next visit: 3 March.\n")
    write(folder, "train", "Organ, St. Anne\n\nTuned to 440 Hz.\n")
    workshop = serve(folder)
    try:
        check("a conflict", "fetched 1, delivered 2, conflicts 1\n", once(folder).stdout)
        both = notes(folder, "train")
        copies = [name for name in both if "-conflict-train-" in name]
        check("both texts are kept", (2, 1, True, "Organ, St. Anne\n\nTuned to 440 Hz.\n"),
              (len(both), len(copies), "3 March" in both[ORGAN], both[copies[0]]))
        check("on both devices", both, notes(folder, "workshop"))
        check("deliver.rs", 0, run(folder, "rustc", "--edition", "2024", "clients/deliver.rs").returncode)
        check("the same change three times", '1: {"outcome":"taken"}\n2: {"outcome":"known"}\n3: {"outcome":"known"}\n', run(folder, "./deliver", "3").stdout)
        check("one note", 3, len(notes(folder, "workshop")))
        check("another key", 401, wrong_key())
        wrong = run(folder, "bin/aimee-sync", "follow", "http://127.0.0.1:8070", AIMEE_NOTES="train", AIMEE_DEVICE="train", AIMEE_SYNC_KEY="another key, also long")
        check("follow ends when it is refused", (1, "the other device: refused, status 401: wrong key\n"), (wrong.returncode, wrong.stderr))
        for name in notes(folder, "train"):
            (folder / "train" / name).unlink()
        once(folder)
        check("a deletion travels", ["2026-10-02-bellows.txt"], list(notes(folder, "workshop")))
    finally:
        log = workshop.stop()
    check("the log", True, "taken: 2026-10-02-bellows.txt, change kiosk-1\nknown: 2026-10-02-bellows.txt, change kiosk-1\n" in log)


def wrong_key():
    connection = HTTPConnection("127.0.0.1", 8070, timeout=10)
    connection.request("GET", "/states", headers={"Authorization": "Bearer something else"})
    return connection.getresponse().status


def clocks(folder):
    """cp -u trusts the clocks: the change of the clock that is ahead wins."""
    if sys.platform != "linux":  # the chapter marks these commands for Linux
        print("left out: cp -u, which only Linux has")
        return
    for name in ("one", "two"):
        (folder / name).mkdir()
    (folder / "one" / "note.txt").write_text("first change\n", encoding="utf-8")
    ahead = time.time() + 600
    os.utime(folder / "one" / "note.txt", (ahead, ahead))
    (folder / "two" / "note.txt").write_text("second change\n", encoding="utf-8")
    run(folder, "cp", "-u", "one/note.txt", "two")
    check("cp -u", "first change\n", (folder / "two" / "note.txt").read_text(encoding="utf-8"))


def retries(folder):
    """Part D: the function of an AI repeats a note whose answer was lost, and the server keeps it twice."""
    if find_spec("requests") is None:
        print("no library requests, so trials/retry_ai.py was not tried")
        return
    for fault, often, status, kept in (("answer", "1", 0, 2), ("answer", "9", 1, 4), ("request", "1", 0, 1)):
        inbox = Program(folder, "", sys.executable, "trials/inbox.py", "8095")
        line = Program(folder, "", sys.executable, "trials/line.py", "8096", "127.0.0.1:8095", fault, often)
        listening(8095)
        listening(8096)
        try:
            result = run(folder, sys.executable, "trials/retry_ai.py", "http://127.0.0.1:8096/notes", "Bellows checked.")
        finally:
            line.stop()
            log = inbox.stop()
        check(f"retry_ai.py, {fault} lost {often} times", (status, kept), (result.returncode, len(log.splitlines())))


def replaced(folder, path, old, new, words):
    """The change must turn the test red."""
    path = folder / path
    text = path.read_text(encoding="utf-8")
    check(f"{path.name} has the place to change once", 1, text.count(old))
    path.write_text(text.replace(old, new), encoding="utf-8")
    result = run(folder, "go", "test", "./sync")
    check(f"a fault is noticed: {words}", (True, True), (result.returncode != 0, words in result.stdout))
    path.write_text(text, encoding="utf-8")


def faults(folder):
    replaced(folder, "sync/change.go", "if loser.Deleted || loser.same(winner) {", "if true {", "is lost")
    replaced(folder, "sync/replica.go", "if mine.Covers(change.State) {", "if false {", "TestAChangeDeliveredTwiceHasOneEffect")
    replaced(folder, "sync/version.go", "(s.ID == other.ID || !other.Version.Includes(s.Version))", "true", "TestABadLine")
    replaced(folder, "sync/version.go", "if v[device] < time {", "if v[device] > time {", "TestIncludes")
    replaced(folder, "sync/version.go", "return a.Device < b.Device", "return false", "TestMergeGivesTheSameOnBothSides")


if unicodedata.unidata_version != "16.0.0":
    print("This test needs a Python with the tables of Unicode 16, as the Rust library has them, such as Python 3.14.")
    sys.exit(77)
if None in (*map(shutil.which, systems.TOOLS), find_spec("pytest")):
    print("This test needs Go, Rust with Cargo, make, a C compiler and pytest.")
    sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary) / "aimee"
    shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("__pycache__", "bin", "target", "collection", "practice", "*.db*"))
    shutil.copytree(COLLECTION, folder / "collection")
    for place, command in (("splitter", ("cargo", "fetch", "--locked")), (".", ("go", "mod", "download"))):
        fetched = run(folder / place, *command)
        if fetched.returncode != 0:
            print("This test needs libraries from the network, and they could not be fetched:", fetched.stderr, sep="\n")
            sys.exit(77)
    aimee(folder)
    post_twice(folder)
    devices(folder)
    clocks(folder)
    retries(folder)
    check("jobs.py", " 0 s: organ.txt, and the worker dies\n 5 s: piano.txt\n10 s: nothing to do\n31 s: organ.txt\n3 printed, 2 stored\n",
          run(folder, sys.executable, "trials/jobs.py").stdout)
    check("kept.py", "at first: ['bellows.txt'] ['bellows.txt'] 81eee985\nchanged:  [] [] 55b49553\n"
          "new note: [] ['spring.txt'] 4fc2c85e\nkept:     1 and 3\n", run(folder, sys.executable, "trials/kept.py").stdout)
    faults(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
