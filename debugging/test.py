"""With the folder `collection` beside the programs: `go build -o bin/ ./cmd/replay`, then `bin/replay collection service.log "terrace winter"`"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
# What differs between the systems: beside this folder in the examples repository, in tools/examples in the book.
sys.path.append(str(next(HERE / up for up in ("..", "../../../tools/examples") if (HERE / up / "systems.py").is_file())))
import systems
WINTER, ROOF, PASSPORT = "2026-01-25-winter-terrace.txt", "2026-06-11-roof-cafe.txt", "2026-03-09-passport.txt"
# The chapter says this name for Windows, and halve.py needs it in full.
REPLAY = "bin/replay.exe" if systems.WINDOWS else "bin/replay"
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, **more):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", **more}
    return subprocess.run(systems.command(folder, command), cwd=folder, capture_output=True, encoding="utf-8", timeout=300, env=env)


def replay(folder, log, query, **more):
    return run(folder, REPLAY, "collection", log, query, **more)


def the_missing_note(folder):
    check("build", 0, run(folder, "go", "build", "-o", "bin/", "./cmd/replay").returncode)
    check("the tests do not see the faults", 0, run(folder, "go", "test", "./query", "./index").returncode)
    result = replay(folder, "service.log", "terrace winter")
    check("the note is missed", (1, f"Found: 0\nMissed: {WINTER}\n"), (result.returncode, result.stdout))
    check("terrace alone finds it", (0, True), (lambda r: (r.returncode, WINTER in r.stdout))(replay(folder, "service.log", "terrace")))
    check("winter alone finds it", f"{WINTER}\nFound: 1\n", replay(folder, "service.log", "winter").stdout)
    lines = (folder / "service.log").read_text(encoding="utf-8").splitlines(keepends=True)
    (folder / "start.log").write_text("".join(lines[:40]), encoding="utf-8")
    check("after a restart it is there", f"{WINTER}\nFound: 1\n", replay(folder, "start.log", "terrace winter").stdout)
    log = replay(folder, "service.log", "terrace winter", AIMEE_LOG="debug").stderr
    check("the log names the step", True, 'node=winter found=1' in log and 'node="(terrace and winter)" found=0' in log)


def halving(folder, query, names):
    result = run(folder, sys.executable, "halve.py", "service.log", str(Path(REPLAY)), "collection", "small.log", query)
    small = (folder / "small.log").read_text(encoding="utf-8").splitlines()
    check(f"halve.py: {query}", (0, names), (result.returncode, [line.split("name=")[1] for line in small]))


def repair(folder):
    shutil.copy(folder / "_repaired" / "order_test.go", folder / "index")
    red = run(folder, "go", "test", "./index").stdout
    check("both new tests are red", True, "FAIL: TestChangedNoteIsFound" in red and "FAIL: TestOrInBothDirections" in red)
    shutil.copy(folder / "_repaired" / "index.go", folder / "index")
    check("they are green after the repair", 0, run(folder, "go", "test", "./index").returncode)
    run(folder, "go", "build", "-o", "bin/", "./cmd/replay")
    for query, found in (("terrace winter", f"{WINTER}\nFound: 1\n"), ("winter or passport", f"{WINTER}\n{PASSPORT}\nFound: 2\n")):
        check(query, (0, found), (lambda r: (r.returncode, r.stdout))(replay(folder, "service.log", query)))


def fuzzing(folder):
    quoted = 'terrace "since:2026-05"'
    check("the quoted date finds nothing", (0, "Found: 0\n"), (lambda r: (r.returncode, r.stdout))(replay(folder, "service.log", quoted)))
    fuzz = run(folder, "go", "test", "./query", "-fuzz", "FuzzParse", "-fuzztime", "30s")
    saved = list((folder / "query").glob("testdata/fuzz/FuzzParse/*"))
    check("the fuzzer finds the fault", (True, 1), (fuzz.returncode != 0, len(saved)))
    check("the saved input stays red", True, run(folder, "go", "test", "./query").returncode != 0)
    shutil.copy(folder / "_repaired" / "lexer.go", folder / "query")
    check("and is green after the repair", 0, run(folder, "go", "test", "./query").returncode)
    run(folder, "go", "build", "-o", "bin/", "./cmd/replay")
    check("the quoted date is refused", 2, replay(folder, "service.log", quoted).returncode)


def the_crash(folder):
    if systems.WINDOWS:
        print("left out: setting.c, because Windows has no cc")
        return
    run(folder, "cc", "-g", "-o", "setting", "setting.c")
    env = {name: value for name, value in os.environ.items() if name != "AIMEE_NOTES"}
    check("setting.c crashes", True, subprocess.run([folder / "setting"], env=env, capture_output=True).returncode < 0)
    check("setting.c with a setting", "The path needs 16 bytes.\n", run(folder, "./setting", AIMEE_NOTES="notes").stdout)


def three_languages(folder):
    lists = run(folder, sys.executable, "gather.py").stdout.splitlines()
    check("gather.py", ["['winter.txt', 'boards.txt']", "['winter.txt', 'boards.txt', 'pool.txt']"], lists)
    the_crash(folder)
    run(folder, "rustc", "--edition", "2024", "-g", "newest.rs")
    panic = run(folder, "./newest", RUST_BACKTRACE="1")
    check("newest.rs panics", (101, True, True), (panic.returncode, "subtract with overflow" in panic.stderr, "newest::newest" in panic.stderr))


if None in map(shutil.which, systems.TOOLS):
    print("This test needs Go, Rust and, except on Windows, make and a C compiler.")
    sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary) / "practice"
    shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("__pycache__", "bin", "testdata", "collection"))
    shutil.copytree(COLLECTION, folder / "collection")
    the_missing_note(folder)
    halving(folder, "terrace winter", [ROOF, WINTER])
    halving(folder, "winter or passport", [PASSPORT])
    repair(folder)
    fuzzing(folder)
    three_languages(folder)
print(f"{len(failures)} failures")
sys.exit(1 if failures else 0)
