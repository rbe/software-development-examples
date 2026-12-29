"""`python3 aimee.py --notes ../collection search the terrace`; with the folder `collection` beside the programs: `python3 imperative.py the terrace`, and the same with `procedural.py`, `objects.py`, `functional.py`, `go run search.go` and, after `rustc --edition 2024 search.rs`, `./search`; `python3 messages.py`; `python3 top.py`; `python3 borders.py`; `python3 flat.py`; `python3 flat_functional.py`"""
import os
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
                          env={**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"})


def python(folder, *words):
    return run(folder, sys.executable, *words).stdout.splitlines()


THE_TERRACE = ["5 2026-06-11-roof-cafe.txt", "4 2026-05-23-terrace-boards.txt", "3 2026-01-25-winter-terrace.txt"]


def small_search(folder):
    program = "search.exe" if os.name == "nt" else "search"
    built = run(folder, "rustc", "--edition", "2024", "search.rs")
    check("search.rs compiles without a warning", (0, ""), (built.returncode, built.stderr))
    run(folder, "go", "build", "-o", "search-go", "search.go")
    check("the terrace", THE_TERRACE, python(folder, "imperative.py", "the", "terrace"))
    for words in (["the", "terrace"], ["terrace"], ["Terrace?"], ["the"], ["café"], ["zebra"], ["terrace", "river"]):
        expected = python(folder, "imperative.py", *words)
        for name in ("procedural.py", "objects.py", "functional.py"):
            check(f"{name} {words}", expected, python(folder, name, *words))
        check(f"search.go {words}", expected, run(folder, str(folder / "search-go"), *words).stdout.splitlines())
        check(f"search.rs {words}", expected, run(folder, str(folder / program), *words).stdout.splitlines())

    import functional
    import objects
    import procedural
    from index import build
    from notes import read_folder
    notes, _ = read_folder(folder / "collection")
    archive = objects.Archive()
    for name, text in notes.items():
        archive.add(objects.Entry(name, text))
    different = [word for word in build(notes)
                 if not procedural.search(notes, [word]) == archive.search([word]) == functional.search(notes, [word])]
    check("three styles, every word of the collection", [], different)
    check("a function as an argument", [(-1, "2026-01-25-winter-terrace.txt"), (-1, "2026-05-23-terrace-boards.txt"),
                                        (-1, "2026-06-11-roof-cafe.txt")],
          functional.search(notes, ["terrace"], lambda found, wanted: min(functional.count_wanted(found, wanted), 1)))


def aimee(folder):
    def search(*words):
        return python(folder, "aimee.py", "--notes", "collection", "search", *words)

    winter = "2026-01-25-winter-terrace.txt: Terrace in winter"
    boards = "2026-05-23-terrace-boards.txt: Terrace boards"
    roof = "2026-06-11-roof-cafe.txt: Café on the roof"
    check("aimee: the terrace", [boards, winter, roof, "Found: 3"], search("the", "terrace"))
    check("aimee: a typo", ['No note has "terace". Searching for "terrace".', winter, boards, roof, "Found: 3"], search("terace"))
    check("aimee: too short", ['No note has "cat". Similar words: at, can, car, cut, eat, sat', "Found: 0"], search("cat"))
    check("aimee: unknown", ["Found: 0"], search("terarce"))

    from index import build
    from notes import read_folder
    from ranking import correct, distance, rank
    notes, _ = read_folder(folder / "collection")
    index = build(notes)
    hits = rank(notes, index, ["the", "terrace"])
    check("the scores", [0.262, 0.254, 0.135], [round(hit.score, 3) for hit in hits])
    check("the same twice", hits, rank(notes, index, ["the", "terrace"]))
    check("no words, unknown words", ([], []), (rank(notes, index, []), rank(notes, index, ["the", "zebra"])))
    check("correct", (["terrace"], ['No note has "terace". Searching for "terrace".']), correct(index, ["terace"]))
    check("nothing to correct", (["the", "terrace"], []), correct(index, ["the", "terrace"]))
    check("distance", 3, distance("kitten", "sitting"))


def small_programs(folder):
    check("messages.py", ["[(-2, 'note.txt'), (-1, 'lease.txt')]"], python(folder, "messages.py"))
    check("top.py", ["Wednesday ['Wednesday', 'Tuesday', 'Monday']", "Wednesday ['Monday', 'Tuesday', 'Wednesday']"],
          python(folder, "top.py"))
    check("borders.py", ["True False", "Bins &lt;b&gt;today&lt;/b&gt;", "Bins btodayb"], python(folder, "borders.py"))
    sums = "{'Ada': 38, 'Ben': 12, 'Cem': 25}"
    check("flat.py", ["Program 1", "75", "Program 2", "42 in the purse", "Program 3", "38", "Program 4", sums,
                      "Program 5", "ADA, BEN, CEM"], python(folder, "flat.py"))
    check("flat_functional.py", [sums], python(folder, "flat_functional.py"))


def types(folder):
    if not shutil.which("mypy"):
        print("left out: mypy is missing")
        return
    check("mypy --strict aimee.py", 0, run(folder, "mypy", "--strict", "aimee.py").returncode)


for tool in ("go", "rustc"):
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    shutil.copytree(COLLECTION, copy / "collection")
    sys.path.insert(0, str(copy))
    small_search(copy)
    aimee(copy)
    small_programs(copy)
    types(copy)
sys.exit(f"{len(failures)} failed" if failures else 0)
