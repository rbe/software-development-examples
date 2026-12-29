"""With the folder `collection` beside the programs: `make`, then `make test`; the small programs are in `parts/`"""
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from importlib.util import find_spec
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, **more):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8", **more}
    return subprocess.run(command, cwd=folder, capture_output=True, encoding="utf-8", timeout=300, env=env)


def makefile(folder):
    nothing = "make: Nothing to be done for 'all'.\n"
    go, rust = "go build -trimpath", "rustc --edition 2024 -O"
    first = run(folder, "make")
    check("make builds both programs", (0, True, True), (first.returncode, go in first.stdout, rust in first.stdout))
    check("a second make does nothing", nothing, run(folder, "make").stdout)
    time.sleep(0.01)
    (folder / "splitter" / "split.rs").touch()
    second = run(folder, "make").stdout
    check("only the changed part is built", (False, True), (go in second, rust in second))
    tests = run(folder, "make", "test")
    check("make test", (0, "40 passed, 3 xfailed"), (tests.returncode, tests.stdout.splitlines()[-1].split(" in ")[0]))

    # A source file that has gone is not newer than anything.
    words = folder / "query" / "words.go"
    text = words.read_text(encoding="utf-8")
    words.unlink()
    check("a missing file is not noticed", nothing, run(folder, "make").stdout)
    run(folder, "make", "clean")
    check("make clean deletes bin", False, (folder / "bin").exists())
    broken = run(folder, "make")
    check("after make clean it is noticed", (2, True), (broken.returncode, "undefined: normalize" in broken.stderr))
    words.write_text(text, encoding="utf-8")
    wrong = (folder / "Makefile").read_text(encoding="utf-8").replace("\t", "    ")
    (folder / "spaces").write_text(wrong, encoding="utf-8")
    check("spaces for the tab", True, "missing separator" in run(folder, "make", "-f", "spaces").stderr)


def reproducible(folder, other):
    shutil.copytree(folder, other)
    for place in (folder, other):
        run(place, "make", "clean")
        run(place, "make")
    for name in ("aimee-query", "split"):
        check(f"bin/{name} is the same from two folders", True,
              (folder / "bin" / name).read_bytes() == (other / "bin" / name).read_bytes())
    for place in (folder, other):
        run(place, "go", "build", "-o", "with-paths", "./cmd/aimee-query")
    check("without -trimpath it differs", False, (folder / "with-paths").read_bytes() == (other / "with-paths").read_bytes())


def small_programs(parts):
    check("tiny.py", "135\n", run(parts, sys.executable, "tiny.py").stdout)
    names = [line.split()[1] for line in run(parts, sys.executable, "-m", "dis", "minutes.py").stdout.splitlines() if "BINARY_OP" in line]
    check("two operations in Python's bytecode", 2, len(names))
    run(parts, "cc", "-c", "minutes.c")
    run(parts, "cc", "-c", "show.c")
    run(parts, "cc", "minutes.o", "show.o", "-o", "show")
    check("show", "135 minutes\n", run(parts, "./show").stdout)
    check("one piece left out", True, "undefined reference to `minutes'" in run(parts, "cc", "show.o", "-o", "x").stderr)
    twice = run(parts, "cc", "minutes.o", "minutes.o", "show.o", "-o", "x").stderr
    check("one piece twice", True, "multiple definition of `minutes'" in twice)
    check("careless.c is linked", 0, run(parts, "cc", "careless.c", "minutes.o", "-o", "careless").returncode)
    run(parts, "cc", "-shared", "-fPIC", "minutes.c", "-o", "libminutes.so")
    run(parts, "cc", "show.c", "-L.", "-lminutes", "-o", "show-lib")
    check("the library is not found", True, "cannot open shared object file" in run(parts, "./show-lib").stderr)
    check("the library is found", "135 minutes\n", run(parts, "./show-lib", LD_LIBRARY_PATH=".").stdout)
    if platform.machine() == "x86_64":
        text = run(parts, "cc", "-O1", "-S", "-masm=intel", "minutes.c", "-o", "-").stdout
        check("the instructions", True, "imul\tedi, edi, 60" in text and "lea\teax, [rdi+rsi]" in text)
        text = run(parts, "cc", "-O1", "-S", "-masm=intel", "missing.c", "-o", "-").stdout
        check("missing.c without a jump", True, "cmovle" in text)
    if shutil.which("node") is None:
        print("left out: node is missing")
        return
    check("loop.js", "71949995760 in", run(parts, "node", "loop.js").stdout[:14])


if sys.platform != "linux":
    print("This test compares messages of the tools on Linux.")
    sys.exit(77)
if None in (shutil.which("go"), shutil.which("rustc"), shutil.which("make"), shutil.which("cc"), find_spec("pytest")):
    print("This test needs Go, Rust, make, a C compiler and pytest.")
    sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary) / "aimee"
    shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("__pycache__", "bin", "collection"))
    shutil.copytree(COLLECTION, folder / "collection")
    makefile(folder)
    reproducible(folder, Path(temporary) / "other")
    small_programs(folder / "parts")
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
