"""With the folder `collection` beside the programs: `make`, then `make test` and `make race`; the service: `AIMEE_NOTES=collection bin/aimeed`"""
import os
import re
import shutil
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


def aimee(folder):
    check("make", 0, systems.make(run, folder).returncode)
    if not systems.WINDOWS:
        check("a second make does nothing", True, systems.nothing_to_do(run(folder, "make").stdout))
    tests = systems.make(run, folder, "test")
    check("make test", (0, "50 passed, 3 xfailed"), (tests.returncode, tests.stdout.splitlines()[-1].split(" in ")[0]))
    check("make race", 0, systems.make(run, folder, "race").returncode)


def put(path, text):
    # In one step, so that the service never sees a half-written note.
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def the_service(folder):
    notes = folder / "watched"
    shutil.copytree(folder / "collection", notes)
    env = {**os.environ, "AIMEE_NOTES": str(notes), "AIMEE_INTERVAL": "50ms", "AIMEE_WORKERS": "3"}
    service = systems.start(folder, "bin/aimeed", stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, encoding="utf-8", env=env)

    def ask(text):
        service.stdin.write(text + "\n")
        service.stdin.flush()

    def lines(number):
        return [service.stdout.readline().strip() for _ in range(number)]

    first, second = lines(2)
    check("the notes are indexed", (f"Watching {notes}: 40 notes", True),
          (first, bool(re.fullmatch(r"Indexed 40 notes in \d+ ms, workers: 3", second))))
    ask("terrace not winter")
    check("a query", ["2026-05-23-terrace-boards.txt", "2026-06-11-roof-cafe.txt", "Found: 2"], lines(3))
    put(notes / "2026-09-01-ladder.txt", "Ladder\n\nA zebra stands on it.\n")
    check("a new note", ["new: 2026-09-01-ladder.txt"], lines(1))
    ask("zebra")
    check("the new note is found", ["2026-09-01-ladder.txt", "Found: 1"], lines(2))
    (notes / "2026-09-01-ladder.txt").write_bytes(b"caf\xe9")
    check("a broken note", ["changed: 2026-09-01-ladder.txt"], lines(1))
    ask("zebra")
    check("its old text is gone", ["Found: 0"], lines(1))
    systems.stop(service)
    rest, problems = service.communicate(timeout=10)
    check("it stops cleanly", ("Stopped.\n", 0), (rest, service.returncode))
    check("the problem is reported", "Skipped: 2026-09-01-ladder.txt is not in UTF-8\n", problems)
    wrong = run(folder, "bin/aimeed", AIMEE_WORKERS="0")
    check("no workers", (1, "AIMEE_WORKERS needs a number from 1\n"), (wrong.returncode, wrong.stderr))


def without_lock(folder):
    source = folder / "index" / "index.go"
    text = source.read_text(encoding="utf-8")
    start = text.index("func (x *Index) Put")
    put(source, text[:start] + re.sub(r"\t(defer )?x\.lock\.\w+\(\)\n", "", text[start:], count=2))
    result = run(folder, "go", "test", "-race", "./index")
    check("without the lock, the race detector reports", True, result.returncode != 0 and "DATA RACE" in result.stdout + result.stderr)
    put(source, text)


def races(folder):
    # A race may hide in a run, but the detector sees the accesses.
    result = run(folder, "go", "run", "-race", "rides.go")
    check("the race in Go", (True, True), (result.returncode != 0, "DATA RACE" in result.stderr))
    for name, output in (("rides_lock.go", "2000000 of 2000000\n"), ("rides_channel.go", "map[north:1000000 south:1000000]\n")):
        result = run(folder, "go", "run", "-race", name)
        check(name, (0, output, ""), (result.returncode, result.stdout, result.stderr))
    if systems.WINDOWS:
        print("left out: rides.c, because Windows has no cc")
    else:
        run(folder, "cc", "-O1", "-o", "rides-c", "rides.c")
        check("the race in C runs", True, run(folder, "./rides-c").stdout.endswith(" of 2000000\n"))
    refused = run(folder, "rustc", "--edition", "2024", "rides.rs")
    check("Rust refuses the race", (1, True), (refused.returncode, "error[E0499]" in refused.stderr))
    run(folder, "rustc", "--edition", "2024", "rides_fixed.rs")
    check("Rust with a lock", "2000000 of 2000000\n", run(folder, "./rides_fixed").stdout)
    stuck = run(folder, "go", "run", "deadlock.go")
    check("the deadlock", (True, True), (stuck.returncode != 0, "all goroutines are asleep - deadlock!" in stuck.stderr))


def lost(folder):
    result = run(folder, "go", "run", "-race", "lost.go")
    check("lost.go has no data race", (0, "", True), (result.returncode, result.stderr, result.stdout.endswith("entries lost\n")))
    source = (folder / "lost.go").read_text(encoding="utf-8")
    start, end = source.index("func get("), source.index("func main(")
    repaired = """func add(word, name string) {
	lock.Lock()
	defer lock.Unlock()
	if !slices.Contains(index[word], name) {
		index[word] = append(index[word], name)
	}
}

"""
    (folder / "found.go").write_text(source[:start] + repaired + source[end:], encoding="utf-8")
    check("the repaired version", "0 of 200000 entries lost\n", run(folder, "go", "run", "found.go").stdout)


def others(folder):
    answer = run(folder, sys.executable, "waiting.py").stdout.splitlines()
    check("waiting.py", ["north: ready", "south: ready", "west: ready"], answer[:3])
    check("waiting together is shorter", True, float(answer[5].split()[-2]) < float(answer[3].split()[-2]))
    if systems.WINDOWS:
        print("left out: too many open files, because PowerShell has no ulimit")
        return
    run(folder, sys.executable, "big.py", "big", "300")
    run(folder, "go", "build", "-o", "bin/", "crowd.go")
    crowd = run(folder, "sh", "-c", "ulimit -n 64; bin/crowd big").stdout.split()
    check("too many open files", True, int(crowd[0]) > 0)


def let_it_crash(folder):
    if shutil.which("elixir") is None:
        print("Left out: desk.exs. Elixir is missing.")
        return
    result = run(folder, "elixir", "desk.exs")
    check("the desk starts again with 0", (0, ["taken: 2", "taken: 3"]),
          (result.returncode, [line for line in result.stdout.splitlines() if line.startswith("taken")]))
    check("and its end is reported", True, "ArithmeticError" in result.stdout + result.stderr)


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
    aimee(folder)
    the_service(folder)
    without_lock(folder)
    races(folder)
    lost(folder)
    others(folder)
    let_it_crash(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
