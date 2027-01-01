"""With the folder `collection` beside the programs: `make`, then `make test`; the service: `AIMEE_NOTES=collection bin/aimeed`"""
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import unicodedata
from importlib.util import find_spec
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
# What differs between the systems: beside this folder in the examples repository, in tools/examples in the book.
sys.path.append(str(next(HERE / up for up in ("..", "../../../tools/examples") if (HERE / up / "systems.py").is_file())))
import systems
TITLES = {"Python": [sys.executable, "title.py"], "Go": ["./title-go"], "Rust": ["./title-rs"]}
EXE = ".exe" if systems.WINDOWS else ""
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, **more):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8", **more}
    return subprocess.run(systems.command(folder, command), cwd=folder, capture_output=True, encoding="utf-8", timeout=300, env=env)


def build(folder):
    check("make", 0, systems.make(run, folder).returncode)
    if not systems.WINDOWS:
        check("a second make does nothing", True, systems.nothing_to_do(run(folder, "make").stdout))
    tests = systems.make(run, folder, "test")
    check("make test", (0, "51 passed, 3 xfailed"), (tests.returncode, tests.stdout.splitlines()[-1].split(" in ")[0]))
    run(folder, "go", "build", "-o", "title-go" + EXE, "title.go")
    run(folder, "rustc", "--edition", "2024", "-o", "title-rs" + EXE, "title.rs")


def start(folder, notes):
    env = {**os.environ, "AIMEE_NOTES": str(notes), "AIMEE_INTERVAL": "50ms"}
    service = systems.start(folder, "bin/aimeed", stdout=subprocess.PIPE, encoding="utf-8", env=env)
    return service, service.stdout.readline()


def put(path, text):
    # In one step, so that the service never sees a half-written note.
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def the_service(folder):
    notes = folder / "watched"
    notes.mkdir()
    put(notes / "old.txt", "old\n")
    service, first = start(folder, notes)
    check("the first line", f"Watching {notes}: 1 notes\n", first)
    put(notes / "2026-09-10-candles.txt", "Buy sixty candles.\n")
    check("a new note", "new: 2026-09-10-candles.txt\n", service.stdout.readline())
    put(notes / "old.txt", "changed\n")
    check("a changed note", "changed: old.txt\n", service.stdout.readline())
    (notes / "old.txt").unlink()
    check("a deleted note", "deleted: old.txt\n", service.stdout.readline())
    systems.stop(service)
    check("SIGTERM stops it cleanly", ("Stopped.\n", 0), (service.stdout.read(), service.wait(10)))
    service, _ = start(folder, notes)
    service.kill()
    check("kill leaves no last word", ("", 1 if systems.WINDOWS else -signal.SIGKILL), (service.stdout.read(), service.wait(10)))
    missing = run(folder, "bin/aimeed", AIMEE_NOTES="nope")
    check("a missing folder", (1, f"open nope: {systems.NO_FILE}\n"), (missing.returncode, missing.stderr))
    wrong = run(folder, "bin/aimeed", AIMEE_INTERVAL="2")
    check("a wrong interval", (1, "AIMEE_INTERVAL needs a time such as 2s or 1m\n"), (wrong.returncode, wrong.stderr))


def rights(folder):
    note = folder / "locked.txt"
    note.write_text("Bins\n", encoding="utf-8")
    for language, command in TITLES.items():
        check(f"{language} reads it", "Bins\n", run(folder, *command, note.name).stdout)
    if os.geteuid() == 0:
        print("left out: root may read everything, so run this test as a normal user")
        return
    note.chmod(0)
    for language, command in TITLES.items():
        check(f"{language} is refused", True, "ermission denied" in run(folder, *command, note.name).stderr)
        if shutil.which("strace"):
            trace = run(folder, "strace", "-f", "-e", "trace=openat", *command, note.name).stderr
            asked = 'openat(AT_FDCWD, "locked.txt", O_RDONLY|O_CLOEXEC) = -1 EACCES' in trace
            check(f"{language} asks with openat", True, asked)
    if not shutil.which("strace"):
        print("left out: strace is missing")


def pipes(folder):
    counted = run(folder, "sh", "-c", "cat collection/*.txt | bin/split | sort | uniq -c | sort -rn | head -n 3").stdout
    check("three words", ["85 the", "24 in", "13 is"], [line.strip() for line in counted.splitlines()])
    told = run(folder, "sh", "-c", "cat nope.txt | wc -l")
    check("the exit code of a pipeline", (0, "0"), (told.returncode, told.stdout.strip()))
    child = run(folder, "sh", "-c", "AIMEE_NOTES=here; export AIMEE_NOTES; sh -c 'AIMEE_NOTES=there'; echo $AIMEE_NOTES")
    check("a child cannot change its parent", "here\n", child.stdout)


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
    fetched = run(folder / "splitter", "cargo", "fetch", "--locked")
    if fetched.returncode != 0:
        print("This test needs three libraries from crates.io, and cargo could not fetch them:", fetched.stderr, sep="\n")
        sys.exit(77)
    build(folder)
    the_service(folder)
    if systems.WINDOWS:
        print("left out: rights and pipes, because for them the chapter goes to Linux, under WSL")
    else:
        rights(folder)
        pipes(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
