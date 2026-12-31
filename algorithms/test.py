"""`python3 aimee.py --notes ../collection search the terrace`; `python3 twice.py`; `python3 search.py`; `python3 sorting.py`; `python3 stamps.py`; `python3 tour.py`; `python3 regulars_fast.py`; `go test regulars_solution.go regulars_test.go`, and with `regulars.go`, the start of the exercise, a red test; `go run search.go`; `rustc --edition 2024 -O search.rs` and then `./search`"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from random import Random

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


WINTER = "2026-01-25-winter-terrace.txt: Terrace in winter"
BOARDS = "2026-05-23-terrace-boards.txt: Terrace boards"
ROOF = "2026-06-11-roof-cafe.txt: Café on the roof"


def aimee(folder):
    def search(*words):
        return python(folder, "aimee.py", "--notes", "collection", "search", *words).stdout.splitlines()

    check("the terrace", [BOARDS, WINTER, ROOF, "Found: 3"], search("the", "terrace"))
    check("a typo", ['No note has "terace". Searching for "terrace".', WINTER, BOARDS, ROOF, "Found: 3"], search("terace"))
    check("too short", ['No note has "cat". Similar words: at, can, car, cut, eat, sat', "Found: 0"], search("cat"))
    check("two letters swapped", ["Found: 0"], search("terarce"))
    check("terrace river", ["Found: 0"], search("terrace", "river"))

    from index import build, lookup
    from notes import read_folder
    from ranking import distance, rank, similar
    notes, _ = read_folder(folder / "collection")
    index = build(notes)
    hits = rank(notes, index, ["the", "terrace"])
    check("the scores", [0.262, 0.254, 0.135], [round(hit.score, 3) for hit in hits])
    check("notes with the, notes with terrace", (34, 3), (len(index["the"]), len(index["terrace"])))
    check("every word: rank finds what lookup finds", [],
          [word for word in index if {hit.source for hit in rank(notes, index, [word])} != lookup(index, [word])])
    check("no words, no hits", [], rank(notes, index, []))
    check("distances", (3, 0, 5, 5, 1, 2), (distance("kitten", "sitting"), distance("bin", "bin"), distance("", "paint"),
                                            distance("paint", ""), distance("terace", "terrace"), distance("terarce", "terrace")))
    check("similar", ["terrace"], similar("terace", list(index)))


def programs(folder):
    from bisect import bisect_left
    from regulars import make_visits, regulars
    from regulars_fast import regulars_fast
    from search import binary, linear
    from sorting import insertion_sort, merge_sort
    from stamps import fewest_known, greedy
    from twice import by_pairs, by_set
    from catalog import make_titles

    chance = Random(7)
    lists = [[chance.randrange(20) for _ in range(size)] for size in range(40)]
    check("sorting", [sorted(values) for values in lists] * 2,
          [insertion_sort(values) for values in lists] + [merge_sort(values) for values in lists])
    numbers = list(range(0, 60, 2))
    check("binary finds what linear finds", [linear(numbers, n) for n in range(-1, 62)], [binary(numbers, n) for n in range(-1, 62)])
    check("binary agrees with bisect", [bisect_left(numbers, n) for n in numbers], [binary(numbers, n) for n in numbers])
    check("nothing to search", None, binary([], 1))
    check("stamps", ([50, 10, 10, 10], 2), (greedy(80), fewest_known(80, {})))
    check("three titles twice", (3, 3), (len(by_pairs(make_titles(500))), len(by_set(make_titles(500)))))
    check("regulars", regulars(make_visits(500)), regulars_fast(make_visits(500)))

    lines = python(folder, "stamps.py").stdout.splitlines()
    check("stamps.py", ["greedy: [50, 10, 10, 10]", "80: 2 stamps, 35 calls, 8 amounts remembered",
                        "160: 4 stamps, 901 calls, 16 amounts remembered", "240: 5 stamps, 22727 calls, 24 amounts remembered",
                        "320: 7 stamps, 573577 calls, 32 amounts remembered"], lines)
    output = python(folder, "tour.py").stdout
    check("tour.py", (["37.5", "30.0"], "orders tried: 40320"),
          (re.findall(r": (\d+\.\d) in", output), output.splitlines()[-1]))

    # Times differ everywhere, so only the shape of the output and clear differences count.
    for name, count in (("twice.py", 3), ("regulars_fast.py", 3), ("search.py", 4), ("sorting.py", 16)):
        result = python(folder, name)
        check(f"{name}: runs", (0, count), (result.returncode, len(result.stdout.splitlines())))
        times = [float(number) for number in re.findall(r"\d+\.\d{4}", result.stdout)]
        slow, fast = {"search.py": (2, 3), "sorting.py": (9, 11)}.get(name, (4, 5))
        check(f"{name}: the fast way is faster", True, times[fast] * 10 < times[slow])


def other_languages(folder):
    subprocess.run(["rustc", "--edition", "2024", "-O", "search.rs"], cwd=folder, check=True)
    check("regulars.go: the start is red", 1, run(folder, "go", "test", "regulars.go", "regulars_test.go").returncode)
    check("regulars_solution.go: green", 0, run(folder, "go", "test", "regulars_solution.go", "regulars_test.go").returncode)
    program = "search.exe" if os.name == "nt" else "search"
    for name, command in (("search.go", ["go", "run", "search.go"]), ("search.rs", [str(folder / program)])):
        found = [line.split()[:2] for line in run(folder, *command).stdout.splitlines()]
        check(name, [["1000", "linear"], ["1000", "binary"], ["1000000", "linear"], ["1000000", "binary"]], found)


for tool in ("go", "rustc"):
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    shutil.copytree(COLLECTION, copy / "collection")
    sys.path.insert(0, str(copy))
    aimee(copy)
    programs(copy)
    other_languages(copy)
sys.exit(f"{len(failures)} failed" if failures else 0)
