"""With the folder `collection` beside the programs: `make`, then `make test`; `python3 big.py big 2000` makes the folder for the measurements"""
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


def search(folder):
    return run(folder, sys.executable, "aimee.py", "--notes", "big", "search", "ladder").stdout


def aimee(folder):
    check("make", 0, systems.make(run, folder).returncode)
    if not systems.WINDOWS:
        check("a second make does nothing", True, systems.nothing_to_do(run(folder, "make").stdout))
    tests = systems.make(run, folder, "test")
    check("make test", (0, "51 passed, 3 xfailed"), (tests.returncode, tests.stdout.splitlines()[-1].split(" in ")[0]))
    run(folder, sys.executable, "big.py", "big", "300")
    with_rust = search(folder)
    check("a search in the big folder", "Found:", with_rust.splitlines()[-1][:6])
    (folder / "bin" / "splitter.so").rename(folder / "away.so")
    check("without the library: the same answer", with_rust, search(folder))
    tests = run(folder, sys.executable, "-m", "pytest", "-q", "test_splitter.py")
    check("without the library: one test notices", "1 failed, 11 passed", tests.stdout.splitlines()[-1].split(" in ")[0])
    (folder / "away.so").rename(folder / "bin" / "splitter.so")


def first_version(folder):
    # The first splitter of the chapter misses four separators of Python.
    source = folder / "splitter" / "src" / "lib.rs"
    text = source.read_text(encoding="utf-8")
    source.write_text(text.replace("text.split(is_space)", "text.split_whitespace()"), encoding="utf-8")
    systems.make(run, folder)
    tests = run(folder, sys.executable, "-m", "pytest", "-q", "test_splitter.py").stdout
    check("split_whitespace is not enough", "1 failed, 11 passed", tests.splitlines()[-1].split(" in ")[0])
    source.write_text(text, encoding="utf-8")
    os.utime(source)
    systems.make(run, folder)


def measurements(folder):
    # Only the order of the names and the equal words are checked, because times differ.
    for program, names in (("bench_split.py", ["Python", "Python again", "Rust"]), ("quick.py", ["Python", "quick", "Rust"]),
                           ("cached.py", ["Python", "quick", "cached", "Rust"])):
        result = run(folder, sys.executable, program, "big")
        check(program, names, [re.split(r"\s+", line.strip(), maxsplit=3)[3] for line in result.stdout.splitlines()[-len(names):]])
    profile = run(folder, sys.executable, "-m", "cProfile", "-s", "tottime", "aimee.py", "--notes", "big", "search", "ladder")
    check("the profile names functions", True, "index.py:5(build)" in profile.stdout)
    result = run(folder, "go", "test", "-run", "XXX", "-bench", "Split", "-benchtime", "10x", "./query").stdout
    check("the benchmark in Go", True, "BenchmarkSplit" not in result or "ns/op" in result)
    run(folder, "rustc", "--edition", "2024", "-O", "grid.rs")
    big = run(folder, "./grid").stdout.splitlines()[-1].split()
    check("columns of a big table are slower", True, float(big[4]) > float(big[3]))


def unsafe(folder):
    result = run(folder, "rustc", "--edition", "2024", "read_byte.rs")
    check("no call without unsafe", (1, True), (result.returncode, "error[E0133]" in result.stderr))
    result = run(folder, sys.executable, "free_twice.py")
    check("memory given back twice", (True, ""), (result.returncode != 0, result.stdout))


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
    first_version(folder)
    measurements(folder)
    unsafe(folder)
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
