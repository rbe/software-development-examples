"""`make`, then `make test`; fetch the model with `python3 embed/fetch.py models/granite-278m.gguf` and start, each in its own terminal, `llama-server -m models/granite-278m.gguf --alias granite-278m --embedding --port 8091`, `python3 embed/service.py` and `AIMEE_NOTES=collection AIMEE_EMBED=http://127.0.0.1:8060 bin/aimeed`"""
# The test needs no model: embed/standin.py takes its place. It only knows a few subjects, so the
# numbers in the chapter cannot be checked here.
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from http.client import HTTPConnection
from importlib.util import find_spec
from pathlib import Path
from urllib.parse import quote, urlencode

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
PASSWORD = "correct horse battery staple"
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, typed=None, **more):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8", **LOCAL, **more}
    return subprocess.run(command, cwd=folder, input=typed, capture_output=True, encoding="utf-8", timeout=900, env=env)


LOCAL = {"no_proxy": "127.0.0.1", "NO_PROXY": "127.0.0.1"}


class Program:
    """A program that runs until stop, from the line that says that it is ready."""

    def __init__(self, folder, ready, *command, **more):
        self.log = tempfile.TemporaryFile("w+", encoding="utf-8")
        self.process = subprocess.Popen(command, cwd=folder, env={**os.environ, **LOCAL, **more},
                                        stdout=self.log, stderr=subprocess.STDOUT)
        self.address = "http://" + self.wait(ready).split("//")[-1].strip()

    def wait(self, text, seconds=30):
        """Return the line with this text as soon as there is one."""
        for _ in range(seconds * 10):
            for line in self.lines():
                if text in line and line.endswith("\n"):
                    return line
            if self.process.poll() is not None:
                break
            time.sleep(0.1)
        raise RuntimeError(f"no {text!r} in:\n" + "".join(self.lines()))

    def lines(self):
        # A second handle, so that the place where the program writes stays the same.
        with open(f"/proc/self/fd/{self.log.fileno()}", encoding="utf-8") as file:
            return file.readlines()

    def stop(self):
        self.process.terminate()
        self.process.wait(timeout=15)


class Browser:
    def __init__(self, service):
        self.host = service.address.removeprefix("http://")
        self.cookie = ""
        login = self.ask("POST", "/login", urlencode({"name": "noor", "password": PASSWORD}), "application/x-www-form-urlencoded")[2]
        self.cookie = login.headers.get_all("Set-Cookie")[0].split(";")[0]

    def ask(self, method, path, body=None, kind="application/json"):
        connection = HTTPConnection(self.host, timeout=10)
        connection.request(method, path, body, {"Content-Type": kind, "Cookie": self.cookie})
        answer = connection.getresponse()
        return answer.status, answer.read().decode(), answer

    def search(self, text, by):
        return [hit["source"] for hit in json.loads(self.ask("GET", f"/search?by={by}&q={quote(text)}")[1])["hits"]]


def replace(path, old, new):
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise RuntimeError(f"{path} must contain this exactly once: {old}")
    path.write_text(text.replace(old, new), encoding="utf-8")


def build(folder):
    check("make", 0, run(folder, "make").returncode)
    tests = run(folder, "make", "test")
    last = tests.stdout.splitlines()[-1]
    check("make test", (0, True), (tests.returncode, re.match(r"\d+ passed, 3 xfailed", last) is not None))
    check("make race", 0, run(folder, "make", "race").returncode)
    check("without Rust", 0, run(folder, "go", "test", "./nearest", "./store/sqlite").returncode)
    named = set(re.findall(r"`(Test\w+)`", (folder / "docs/threats.md").read_text(encoding="utf-8")))
    written = set()
    for path in folder.rglob("*_test.go"):
        written |= set(re.findall(r"^func (Test\w+)\(", path.read_text(encoding="utf-8"), re.MULTILINE))
    check("the tests in docs/threats.md", set(), named - written)


def traces_without_the_settings(folder):
    """The counter-check of the chapter: each of the two measures is needed."""
    path = folder / "store" / "sqlite" / "sqlite.go"
    original = path.read_text(encoding="utf-8")
    for what, old in (("secure_delete", ', "secure_delete(1)"'), ("wipe", "Delete(owner core.Owner, name string) error {\n\tdefer s.wipe()")):
        replace(path, old, old.replace("\tdefer s.wipe()", "") if what == "wipe" else "")
        result = run(folder, "go", "test", "-run", "TestNothingIsLeft", "./store/sqlite")
        check(f"without {what}", (1, True), (result.returncode, "still there: [name title vector word]" in result.stdout))
        path.write_text(original, encoding="utf-8")


def search_and_delete(folder):
    model = Program(folder, "Stand-in", sys.executable, "embed/standin.py", "0")
    embed = Program(folder, "Turning texts", sys.executable, "embed/service.py", AIMEE_MODEL=model.address, AIMEE_EMBED_PORT="0")
    programs = [model, embed]
    try:
        check("user noor", 0, run(folder, "bin/aimeed", "user", "noor", typed=PASSWORD + "\n").returncode)
        aimeed = Program(folder, "Listening on", folder / "bin" / "aimeed", AIMEE_NOTES="collection", AIMEE_PORT="0", AIMEE_EMBED=embed.address)
        programs.append(aimeed)
        aimeed.wait("Learned: 40 notes")
        noor = Browser(aimeed)
        check("a question in words", [], noor.search("Where can we sit outside?", "best"))
        check("by meaning", True, "2026-05-14-beer-garden.txt" in noor.search("Where can we sit outside?", "meaning"))
        check("both on the page", True, 'value="both" selected' in noor.ask("GET", "/?q=outside")[1])
        check("unknown way", (400, True), (lambda a: (a[0], "best, both, meaning, newest, words" in a[1]))(noor.ask("GET", "/search?by=moon&q=x")))
        parts(folder, embed.address)
        evaluate(folder, aimeed.address, noor)

        note = json.dumps({"title": "Second floor", "text": "The neighbors behind the door told me in confidence."})
        name = json.loads(noor.ask("POST", "/notes", note)[1])["name"]
        aimeed.wait("Learned: 1 notes")
        check("the new note, by meaning", name, noor.search("Who has a key?", "meaning")[0])
        check("traces before", False, all(line.endswith(" 0 times") for line in traces(folder)))
        noor.ask("POST", f"/note/{name}/delete")
        check("neither search finds it", (False, []), (name in noor.search("Who has a key?", "meaning"), noor.search("confidence", "best")))
        check("no traces after", ["aimee.db: 0 times", "aimee.db-wal: 0 times"], traces(folder))
        check("undo still has it", True, "Bring back: Second floor" in noor.ask("GET", "/")[1])

        embed.stop()
        check("without the service", (503, 200), (noor.ask("GET", "/search?by=both&q=terrace")[0], noor.ask("GET", "/search?q=terrace")[0]))
        check("the log keeps no question", False, any("confidence" in line or "key" in line for line in aimeed.lines()))
    finally:
        for program in reversed(programs):
            program.stop()


def traces(folder):
    return run(folder, sys.executable, "parts/traces.py", "confidence", "aimee.db", "aimee.db-wal").stdout.splitlines()


def parts(folder, address):
    lines = run(folder, sys.executable, "parts/similar.py", "outside", "Under the chestnut", "Pumpkin soup", AIMEE_EMBED=address).stdout.splitlines()
    check("similar.py", ["4 numbers: 0.995 0.000 0.000 0.100 ...", "1.00  Under the chestnut", "0.00  Pumpkin soup"], lines)
    lines = run(folder, sys.executable, "parts/diluted.py", "collection", AIMEE_EMBED=address).stdout.splitlines()
    check("diluted.py", (6, True), (len(lines), "refused, status 422" in lines[-1]))
    made = run(folder, sys.executable, "parts/parcels.py", "parcels", "30").stdout.splitlines()
    check("parcels.py", (21, "Where is parcel 27611?\t27611\tparcel-00000.txt", 30), (len(made), made[1], len(list((folder / "parcels").iterdir()))))


def evaluate(folder, address, noor):
    result = run(folder, sys.executable, "clients/evaluate.py", "collection/questions.tsv",
                 AIMEE_SERVICE=address, AIMEE_SESSION=noor.cookie.split("=")[1])
    lines = [line.split() for line in result.stdout.splitlines()]
    # These rows need no model, so they are those of the chapter.
    check("evaluate.py", [["best", "words", "19/20", "19/22", "19/19"], ["best", "question", "0/20", "0/22", "0/0"],
                          ["words", "question", "11/20", "17/22", "17/95"]], lines[1:4])


def cells(folder):
    """The index over the vectors of the stand-in: with all cells open, it finds everything."""
    path = folder / "parts" / "cells.py"
    path.write_text(path.read_text(encoding="utf-8").replace("CELLS = 50", "CELLS = 5").replace("(vectors, 50)", "(vectors, 20)"), encoding="utf-8")
    lines = run(folder, sys.executable, "parts/cells.py", "aimee.db").stdout.splitlines()
    check("cells.py", ("40 vectors in 5 cells", True), (lines[0], "10.0 of 10 found" in lines[-1]))


def servers(folder):
    """servers.py with a program that takes the place of llama-server, on free ports."""
    ports = []
    for _ in range(3):
        with socket.create_server(("127.0.0.1", 0)) as free:
            ports.append(str(free.getsockname()[1]))
    path = folder / "servers.py"
    text = path.read_text(encoding="utf-8")
    for old, new in zip(("8091", "8060", "8090"), ports):
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    (folder / "models").mkdir(exist_ok=True)
    llama = folder / "models" / "llama-server"
    llama.write_text(f"#!/bin/sh\nwhile [ \"$1\" != --port ]; do shift; done\nexec {sys.executable} embed/standin.py $2\n", encoding="utf-8")
    llama.chmod(0o755)
    here = {"PATH": f"{folder / 'models'}:{os.environ['PATH']}", "AIMEE_MODEL": f"http://127.0.0.1:{ports[0]}", "AIMEE_EMBED_PORT": ports[1]}
    program = Program(folder, "Ctrl and C", sys.executable, "servers.py", "MODEL.gguf", **here)
    check("servers.py starts three", [f"Port {port} answers.\n" for port in ports], program.lines()[:3])
    again = run(folder, sys.executable, "servers.py", **here)
    check("not twice", (1, f"Port {ports[0]} is taken. Does an older server still run?\n"), (again.returncode, again.stderr))
    program.process.send_signal(signal.SIGINT)
    check("servers.py ends", 0, program.process.wait(timeout=15))
    alive = []
    for port in ports:
        with socket.socket() as probe:
            alive.append(probe.connect_ex(("127.0.0.1", int(port))) == 0)
    check("and stops them all", [False] * 3, alive)


def main():
    if sys.platform != "linux":
        print("The rights on files and /proc are checked in the way of Linux. Try the programs by hand.")
        sys.exit(77)
    missing = [tool for tool in ("go", "cargo", "make", "gcc") if shutil.which(tool) is None]
    missing += ["pytest"] if find_spec("pytest") is None else []
    missing += ["Python 3.12"] if sys.version_info < (3, 12) else []
    if missing:
        print("Missing:", ", ".join(missing))
        sys.exit(77)
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary) / "aimee"
        shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("bin", "target", "models", "__pycache__", "*.db*"))
        shutil.copytree(COLLECTION, folder / "collection")
        build(folder)
        search_and_delete(folder)
        cells(folder)
        servers(folder)
        traces_without_the_settings(folder)
    print(f"{len(failures)} failed" if failures else "All as expected.")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
