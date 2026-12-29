"""`go test .`, `go run .` and then <http://127.0.0.1:8085>; with a server and Podman: `sh deliver.sh`"""
# The delivery is not tested here, because it needs a server.
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STARTS = ["Friday, 26 March, 21:25", "Saturday, 27 March, 09:25", "Saturday, 27 March, 14:25",
          "Sunday, 28 March, 05:25", "Sunday, 28 March, 06:10", "Sunday, 28 March, 07:00"]
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def go(folder, *arguments):
    done = subprocess.run(["go", *arguments], cwd=folder, capture_output=True, encoding="utf-8", timeout=600, env={**os.environ, "CGO_ENABLED": "0"})
    return done.returncode, done.stdout + done.stderr


def with_fault(folder, name, old, new, *arguments):
    """What go says while one text in one file is replaced."""
    path = folder / name
    source = path.read_text(encoding="utf-8")
    check(f"{name} has {old!r} once", 1, source.count(old))
    path.write_text(source.replace(old, new), encoding="utf-8")
    result = go(folder, *arguments)
    path.write_text(source, encoding="utf-8")
    return result


def visit(address):
    """The status and the text of a page."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for attempt in range(50):
        try:
            with opener.open(address, timeout=10) as answer:
                return answer.status, answer.read().decode()
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode()
        except OSError:
            time.sleep(0.2)
    return 0, "nobody answers"


def serve(folder):
    program = folder / ("bread.exe" if os.name == "nt" else "bread")
    check("go build", (0, ""), go(folder, "build", "-o", program.name, "."))
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        place = f"127.0.0.1:{free.getsockname()[1]}"
    server = subprocess.Popen([str(program)], cwd=folder, stderr=subprocess.DEVNULL, env={**os.environ, "BREAD_LISTEN": place, "TZ": "UTC"})
    try:
        status, text = visit(f"http://{place}/?ready=2027-03-28T08:00")
        check("the page, in the night in which the clocks change", (200, STARTS), (status, re.findall(r"<strong>(.+?)</strong>", text)))
        status, text = visit(f"http://{place}/bread.ics?ready=2027-03-28T08:00")
        check("the calendar", (200, 6, 6), (status, text.count("BEGIN:VEVENT"), text.count("BEGIN:VALARM")))
        check("its first event", True, "DTSTART:20270326T202500Z\r\nSUMMARY:Feed the starter\r\n" in text)
        check("a time that nobody can read", 400, visit(f"http://{place}/?ready=soon")[0])
    finally:
        server.terminate()
        server.wait()
    wrong = subprocess.run([str(program)], cwd=folder, capture_output=True, encoding="utf-8", timeout=20, env={**os.environ, "BREAD_ZONE": "Europe/Nowhere"})
    check("a wrong zone stops the program", True, wrong.returncode != 0 and "Europe/Nowhere" in wrong.stderr)


if not shutil.which("go"):
    print("skipped: go is missing")
    sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary).resolve() / "bread"
    shutil.copytree(HERE, folder)
    check("go vet", (0, ""), go(folder, "vet", "."))
    code, text = go(folder, "test", ".")
    check("go test", 0, code)
    if code:
        print(text)
    check("the program brings the time zones along", True, "time/tzdata" in go(folder, "list", "-deps", ".")[1].split())
    check("the tests find a calculation by the hands of the clock", True, "clocks go forward" in with_fault(
        folder, "plan.go", "ready.Add(-time.Duration(steps[i].Minutes) * time.Minute)",
        "time.Date(ready.Year(), ready.Month(), ready.Day(), ready.Hour(), ready.Minute()-steps[i].Minutes, 0, 0, ready.Location())", "test", ".")[1])
    check("the tests find a warning that comes too early", True, "TestTooLate" in with_fault(folder, "page.go", "late > 0", "late >= 0", "test", ".")[1])
    serve(folder)
sys.exit(f"{len(failures)} failed" if failures else 0)
