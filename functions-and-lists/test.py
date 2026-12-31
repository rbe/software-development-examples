"""`python3 aimee.py add TEXT...`, `list`, `find WORD` or `words`; `python3 show.py`, `shorten.py`, `scope.py`, `boxes.py`, `drinks.py`; `go run drinks.go`; `rustc --edition 2024 drinks.rs` and then `./drinks`; in the folder `count`, `go test count.go count_test.go`"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXE = ".exe" if os.name == "nt" else ""
USAGE = "Aimee knows these commands: add TEXT..., list, find WORD, words"
NOTES = [line for line in (HERE / "notes.txt").read_text(encoding="utf-8").splitlines() if line]
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, command, text=""):
    return subprocess.run(command, cwd=folder, input=text, capture_output=True, encoding="utf-8", timeout=60,
                          env={**os.environ, "PYTHONUTF8": "1"})


def python(folder, *words, typed=""):
    return run(folder, [sys.executable, *words], typed)


def aimee(folder):
    notes = folder / "notes.txt"
    before = notes.read_text(encoding="utf-8")

    def lines(*words):
        return python(folder, "aimee.py", *words).stdout.splitlines()

    check("list", [f"{number} {note}" for number, note in enumerate(NOTES, start=1)], lines("list"))
    drill = ["Lent the drill to Nora, and the long ladder too.", "Drill bits are in the red tin.", "Found: 2"]
    check("find: capitals and punctuation make no difference", [drill, drill], [lines("find", "Drill"), lines("find", "drill!")])
    check("find: whole words only", ["Ask the art teacher about the Saturday course.", "Found: 1"], lines("find", "art"))
    check("find: nothing", ["Found: 0"], lines("find", "banana"))
    check("words", (10, "26 the"), (len(lines("words")), lines("words")[0]))
    for word in ("the drill", "", "?"):
        result = python(folder, "aimee.py", "find", word)
        check(f"find: refuses {word!r}", (1, "I can look for one word at a time."), (result.returncode, result.stderr.strip()))
    for words in ([], ["lsit"], ["list", "all"], ["find"], ["find", "the", "drill"], ["Buy", "milk"]):
        result = python(folder, "aimee.py", *words)
        check(f"refuses {words}", (1, USAGE, ""), (result.returncode, result.stderr.strip(), result.stdout))
    for text in ("", "   ", "\n"):
        result = python(folder, "aimee.py", "add", text)
        check(f"add: refuses {text!r}", (1, "A note needs some text. Nothing was saved."), (result.returncode, result.stderr.strip()))
    check("the file is unchanged so far", before, notes.read_text(encoding="utf-8"))

    check("add: words", ["Noted: Soup: more salt after all.", "Notes so far: 21"], lines("add", "Soup:", "more", "salt", "after", "all."))
    check("add: a line break becomes a space", ["Noted: Eggs and flour", "Notes so far: 22"], lines("add", "Eggs\nand flour"))
    check("add: asks", "What should I remember? Noted: Buy tea\nNotes so far: 23\n",
          python(folder, "aimee.py", "add", typed="Buy tea\n").stdout)
    check("add: the file", before + "Soup: more salt after all.\nEggs and flour\nBuy tea\n", notes.read_text(encoding="utf-8"))

    code = ("import aimee; print(aimee.split_words('What?! - No, \"Café\".'));"
            "print(aimee.find(['Start the car', 'Buy ART supplies!'], 'art'));"
            "print(aimee.count_words(['Tea, tea and milk.', 'No tea!']))")
    check("functions, imported", ["['what', 'no', 'café']", "['Buy ART supplies!']", "{'tea': 3, 'and': 1, 'milk': 1, 'no': 1}"],
          python(folder, "-c", code).stdout.splitlines())


def small_programs(folder):
    for name, expected in (("shorten", ["The soup need...", "Buy milk"]), ("scope", ["1"]), ("boxes", ["5"]),
                           ("show", [f"{number} {note}" for number, note in enumerate(NOTES, start=1)])):
        check(name, expected, python(folder, name + ".py").stdout.splitlines())
    subprocess.run(["rustc", "--edition", "2024", "drinks.rs"], cwd=folder, check=True)
    for language, command in (("Python", [sys.executable, "drinks.py"]), ("Go", ["go", "run", "drinks.go"]),
                              ("Rust", [str(folder / ("drinks" + EXE))])):
        check(f"drinks in {language}", ["tea 3", "coffee 1", "juice 0"], run(folder, command).stdout.splitlines())


def exercise_in_go(folder):
    start = run(folder / "count", ["go", "test", "count.go", "count_test.go"])
    check("count.go: the test complains about the start file", (True, True),
          (start.returncode != 0, "got  map[]\nwant map[and:1 milk:1 no:1 tea:3]" in start.stdout.replace("        ", "")))
    shutil.copy(folder / "count" / "solution" / "count.go", folder / "count")
    check("count.go: the solution passes", 0, run(folder / "count", ["go", "test", "count.go", "count_test.go"]).returncode)
    check("count.go: the notes in main", "map[and:1 buy:1 in:1 is:1 milk:1 red:1 tea:2 the:1 tin:1]\n",
          run(folder / "count", ["go", "run", "count.go"]).stdout)


for tool in ("go", "rustc"):
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    small_programs(copy)
    aimee(copy)
    exercise_in_go(copy)
sys.exit(f"{len(failures)} failed" if failures else 0)
