"""`python3 aimee.py --notes ../collection search terrace`; `python3 slow.py`; `python3 compare.py`; `python3 lists.py`; `python3 lookup.py`; `python3 chain.py`; `python3 buckets.py`; `python3 tree.py FOLDER`; `python3 garden.py`; `python3 search_tree.py`; `go test unique_solution.go unique_test.go`, and with `unique.go`, the start of the exercise, a red test; `go run fields.go`; `go run bounds.go`, which stops with an error on purpose; `rustc --edition 2024 bounds.rs` and then `./bounds`"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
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


def run(folder, *command):
    return subprocess.run(command, cwd=folder, capture_output=True, encoding="utf-8", timeout=120,
                          env={**os.environ, "PYTHONUTF8": "1"})


def python(folder, *words):
    return run(folder, sys.executable, *words)


def searching(folder):
    def names(*words):
        lines = python(folder, "aimee.py", "--notes", "collection", "search", *words).stdout.splitlines()
        check(f"search {words}: the number", f"Found: {len(lines) - 1}", lines[-1])
        return [line.split(":")[0] for line in lines[:-1]]

    terrace = ["2026-01-25-winter-terrace.txt", "2026-05-23-terrace-boards.txt", "2026-06-11-roof-cafe.txt"]
    check("terrace", terrace, names("terrace"))
    check("Terrace?", terrace, names("Terrace?"))
    check("café terrace", ["2026-06-11-roof-cafe.txt"], names("café", "terrace"))
    check("the order does not matter", ["2026-06-11-roof-cafe.txt"], names("terrace café"))
    check("terrace river", [], names("terrace", "river"))
    result = python(folder, "aimee.py", "--notes", "collection", "search", "?")
    check("search ?", (1, "I need at least one word to search for."), (result.returncode, result.stderr.strip()))
    check("find is gone", 1, python(folder, "aimee.py", "--notes", "collection", "find", "terrace").returncode)

    sys.path.insert(0, str(folder))
    from index import build, lookup
    from many import make_notes
    from notes import read_folder
    from slow import find
    from text import split
    notes, _ = read_folder(folder / "collection")
    index = build(notes)
    check("every word of the collection: index and walk agree", [],
          [word for word in index if set(find(notes, word)) != lookup(index, [word])])
    lookup(index, ["terrace"]).clear()
    check("an answer that is changed leaves the index alone", 3, len(lookup(index, ["terrace"])))
    check("no words, no notes", set(), lookup(index, []))
    check("hail on three days", ["1999-05-08-garden.txt", "1999-06-12-garden.txt", "1999-07-17-garden.txt"],
          find(make_notes(100), "hail"))
    check("the last day of the diary", "2026-09-15-garden.txt", list(make_notes(10_000))[-1])
    check("words per note", 201, len(split(make_notes(1)["1999-05-01-garden.txt"])))


def structures(folder):
    check("chain.py", ["tulips", "beans", "peas", "roses", "True"], python(folder, "chain.py").stdout.splitlines())
    lines = python(folder, "buckets.py").stdout.splitlines()
    check("buckets.py", ("3 [['pears', 9], ['spare', 1]]", "6 [['hail', 3], ['frost', 48]]", "3 None"), (lines[3], lines[6], lines[8]))
    check("garden.py", "['gate', 'shed', 'compost', 'bees']", python(folder, "garden.py").stdout.strip())
    (folder / "diary/1999/spring").mkdir(parents=True)
    (folder / "diary/2000").mkdir()
    for name in ("1999/may.txt", "1999/spring/beans.txt", "1999/spring/peas.txt", "2000/june.txt", "plan.txt"):
        (folder / "diary" / name).touch()
    check("tree.py", ["1999", "    spring", "2000", "Files: 5"], python(folder, "tree.py", "diary").stdout.splitlines())

    # Times differ everywhere, so only the shape of the output and clear differences count.
    for name, lines in (("slow.py", 3), ("compare.py", 12), ("lists.py", 10), ("lookup.py", 12), ("search_tree.py", 4)):
        result = python(folder, name)
        check(f"{name}: runs", (0, lines), (result.returncode, len(result.stdout.splitlines())))
        numbers = [float(number) for number in re.findall(r"\d+\.\d{4}", result.stdout)]
        if name == "compare.py":
            check("compare.py: 10,000 notes, the index is faster", True, numbers[8] * 100 < numbers[6])
        if name == "lookup.py":
            check("lookup.py: a million names, the set is faster", True, numbers[7] * 100 < numbers[6])
            check("lookup.py: a million names, the tree is faster than the list", True, numbers[8] * 100 < numbers[6])
        if name == "search_tree.py":
            check("search_tree.py", ["['beans', 'dew', 'frost', 'hail', 'peas', 'rain', 'snow']", "frost: True fog: False"],
                  result.stdout.splitlines()[:2])
            check("search_tree.py: sorted input is slow", True, numbers[1] * 20 < numbers[0])


def other_languages(folder):
    check("unique.go: the start is red", 1, run(folder, "go", "test", "unique.go", "unique_test.go").returncode)
    check("unique_solution.go: green", 0, run(folder, "go", "test", "unique_solution.go", "unique_test.go").returncode)
    check("fields.go", "Bins 10", run(folder, "go", "run", "fields.go").stdout.strip())
    result = run(folder, "go", "run", "bounds.go")
    check("bounds.go", ("peas\nroses\n", True),
          (result.stdout, "index out of range [3] with length 3" in result.stderr))
    subprocess.run(["rustc", "--edition", "2024", "bounds.rs"], cwd=folder, check=True)
    program = "bounds.exe" if os.name == "nt" else "bounds"
    check("bounds.rs", ["peas", "roses", "There is no bed 3."], run(folder, str(folder / program)).stdout.splitlines())


for tool in ("go", "rustc"):
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    shutil.copytree(COLLECTION, copy / "collection")
    searching(copy)
    structures(copy)
    other_languages(copy)
sys.exit(f"{len(failures)} failed" if failures else 0)
