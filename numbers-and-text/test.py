"""`python3 aimee.py add TEXT...`, `list`, `find WORD` or `words`; `python3 look.py WORD...`, `guests.py`; `cc days.c -o days` and then `./days 25`, the same with `grows.c`; `go run days.go 25`; `rustc --edition 2024 days.rs` and then `./days 25`, the same with `days_checked.rs`"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# What differs between the systems: beside this folder in the examples repository, in tools/examples in the book.
sys.path.append(str(next(HERE / up for up in ("..", "../../../tools/examples") if (HERE / up / "systems.py").is_file())))
import systems
NOTES = (HERE / "notes.txt").read_text(encoding="utf-8").splitlines()
USAGE = "Aimee knows these commands: add TEXT..., list, find WORD, words"
BIGGEST = 2147483647
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, typed=""):
    return subprocess.run(systems.command(folder, command), cwd=folder, input=typed, capture_output=True, encoding="utf-8", timeout=60,
                          env={**os.environ, "PYTHONUTF8": "1"})


def python(folder, *words, typed=""):
    return run(folder, sys.executable, *words, typed=typed)


def functions(folder):
    code = r"""
from text import normalize, split
print(normalize("Mu\u0308ller") == normalize("MÜLLER"), normalize("STRASSE") == normalize("Straße"))
print(normalize("paypal") == normalize("p\u0430ypal"))
print(split("What?! – No, “Café”. (2026-05-14) \u200bC++ don't"), split("?! –"), split(""))
from aimee import date_of
print([date_of(note) for note in ("2026-05-14 Call", "2026-05-14", "14.05.2026 Call", "2026/05/14", "20260514ab", "Tea", "")])
"""
    check("text.py and date_of", ["True True", "False", """['what', 'no', 'café', '2026-05-14', 'c', "don't"] [] []""",
                                  "['2026-05-14', '2026-05-14', '', '', '', '', '']"],
          python(folder, "-c", code).stdout.splitlines())


def aimee(folder):
    def lines(*words):
        return python(folder, "aimee.py", *words).stdout.splitlines()

    order = [0, 7, 6, 2, 4, 5, 1, 3]
    check("list: by date", [f"{number} {NOTES[place]}" for number, place in enumerate(order, start=1)], lines("list"))
    stove = [NOTES[1], NOTES[3], "Found: 2"]
    for word in ("Müller", "MÜLLER", "Mu\u0308ller", "müller!"):
        check(f"find {word}", stove, lines("find", word))
    for word, place in (("STRASSE", 4), ("straße", 4), ("back", 5), ("i", 5), ("café", 2)):
        check(f"find {word}", [NOTES[place], "Found: 1"], lines("find", word))
    for word in ("banana", "Mull"):
        check(f"find {word}: nothing", ["Found: 0"], lines("find", word))
    for word in ("the drill", "", "?"):
        result = python(folder, "aimee.py", "find", word)
        check(f"find: refuses {word!r}", (1, "I can look for one word at a time."), (result.returncode, result.stderr.strip()))
    check("words", ["5 the", "3 on", "2 in", "2 müller", "2 thursday"], lines("words")[:5])
    check("wrong command", USAGE, python(folder, "aimee.py", "lsit").stderr.strip())
    before = (folder / "notes.txt").read_text(encoding="utf-8")
    check("add keeps the original", ["Noted: STRAßE Mu\u0308ller", "Notes so far: 9"], lines("add", "STRAßE", "Mu\u0308ller"))
    check("add: the file", before + "STRAßE Mu\u0308ller\n", (folder / "notes.txt").read_text(encoding="utf-8"))


def small_programs(folder):
    check("look.py", ["U+0075  75  LATIN SMALL LETTER U", "U+0308  cc 88  COMBINING DIAERESIS"],
          python(folder, "look.py", "u\u0308").stdout.splitlines())
    check("guests.py", ["Åsa", "Chloé", "José", "Müller", "Ute", "Zoë"], python(folder, "guests.py").stdout.splitlines())
    check("guests.txt: 30 bytes, no UTF-8", (30, "\ufffd"),
          (len((folder / "guests.txt").read_bytes()), (folder / "guests.txt").read_bytes().decode("utf-8", "replace")[2]))


def overflow(folder):
    def answers(*command):
        return [run(folder, *command, days).stdout.strip() for days in ("24", "25", "50")]

    def build(*command):
        subprocess.run(systems.command(folder, command), cwd=folder, check=True)

    right = "24 days = 2073600000 milliseconds"
    wrapped = [right, "25 days = -2134967296 milliseconds", "50 days = 25032704 milliseconds"]
    check("days.go", wrapped, answers("go", "run", "days.go"))
    build("rustc", "--edition", "2024", "days.rs")
    check("days.rs stops", [right, "", ""], answers("./days"))
    check("days.rs: the reason", True, "attempt to multiply with overflow" in run(folder, "./days", "25").stderr)
    build("rustc", "-O", "--edition", "2024", "days.rs")
    check("days.rs with -O wraps", wrapped, answers("./days"))
    build("rustc", "-O", "--edition", "2024", "days_checked.rs")
    check("days_checked.rs", [right, "25 days are too many for this program.", "50 days are too many for this program."],
          answers("./days_checked"))
    if systems.WINDOWS:
        print("left out: days.c and grows.c, because Windows has no cc")
        return
    # C promises nothing for an overflow, so only the report of the compiler's own check is compared.
    build("cc", "-fsanitize=undefined", "days.c", "-o", "days")
    check("days.c", right, run(folder, "./days", "24").stdout.strip())
    check("days.c: nothing to report", "", run(folder, "./days", "24").stderr)
    # gcc multiplies the constants first, clang goes step by step, so the numbers in the report differ
    check("days.c: overflow reported", True, "signed integer overflow" in run(folder, "./days", "25").stderr)
    build("cc", "-fsanitize=undefined", "grows.c", "-o", "grows")
    check("grows.c", "6 is greater than 5", run(folder, "./grows", "5").stdout.strip())
    check("grows.c: overflow reported", True, "signed integer overflow" in run(folder, "./grows", str(BIGGEST)).stderr)


for tool in systems.TOOLS:
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    functions(copy)
    small_programs(copy)
    overflow(copy)
    aimee(copy)
sys.exit(f"{len(failures)} failed" if failures else 0)
