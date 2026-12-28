"""`python3 aimee.py TEXT...` or `python3 aimee.py`, `python3 saving.py`, `go run saving.go`, or `rustc --edition 2024 saving.rs` and then `./saving`"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXE = ".exe" if os.name == "nt" else ""
QUESTION = "What should I remember?\n> "
REFUSED = "A note needs some text. Nothing was saved."
# What notes.txt holds after chapter 1: four notes and five empty lines
OLD = ["The bike lock code is in the blue folder.", "", "", "", "", "", "The spare key is with the neighbors.",
       "The dentist moved to Mill Street 4.", "Paint in the hall: chalk white, two coats."]
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, command, text=""):
    # Python reads the keyboard in the encoding of the system, but a pipe needs to be told
    return subprocess.run(command, cwd=folder, input=text, capture_output=True, encoding="utf-8", timeout=20,
                          env={**os.environ, "PYTHONUTF8": "1"})


def aimee(folder):
    notes = folder / "notes.txt"

    def start(*words, typed=""):
        notes.write_text("\n".join(OLD) + "\n", encoding="utf-8")
        result = run(folder, [sys.executable, "aimee.py", *words], typed)
        return result, notes.read_text(encoding="utf-8").splitlines()[len(OLD):]

    result, added = start("Café:", "closed", "on", "Monday")
    check("aimee: note as arguments, empty lines not counted",
          ("Noted: Café: closed on Monday\nNotes so far: 5\n", ["Café: closed on Monday"]), (result.stdout, added))
    result, added = start(typed="  Buy milk \n")
    check("aimee: asks without arguments", (f"{QUESTION}Noted: Buy milk\nNotes so far: 5\n", ["Buy milk"]),
          (result.stdout, added))
    for name, words, typed in (("empty argument", [""], ""), ("argument of spaces", ["   "], ""),
                               ("only Enter", [], "\n"), ("spaces and Enter", [], "   \n")):
        result, added = start(*words, typed=typed)
        check(f"aimee: refuses, {name}", (1, REFUSED, []), (result.returncode, result.stderr.strip(), added))
    result, added = start()
    check("aimee: end of input writes nothing", (True, []), ("EOFError" in result.stderr, added))
    notes.unlink()
    run(folder, [sys.executable, "aimee.py", "First"])
    check("aimee: creates the file", "First\n", notes.read_text(encoding="utf-8"))


def saving(folder):
    subprocess.run(["go", "build", "-o", "saving-go" + EXE, "saving.go"], cwd=folder, check=True)
    subprocess.run(["rustc", "--edition", "2024", "saving.rs"], cwd=folder, check=True)
    programs = {"Python": [sys.executable, "saving.py"], "Go": [str(folder / ("saving-go" + EXE))],
                "Rust": [str(folder / ("saving" + EXE))]}
    for language, command in programs.items():
        for price, months in ((240, 7), (245, 7), (246, 8), (0, 0)):
            check(f"saving in {language}: price {price}", f"Price: Saved per month: Months: {months}\n",
                  run(folder, command, f"{price}\n35\n").stdout)
        for typed in ("240\n0\n", "240\n-5\n"):
            result = run(folder, command, typed)
            check(f"saving in {language}: refuses {typed!r}", (1, True),
                  (result.returncode, "That way it takes forever." in result.stderr))
        result = run(folder, command, "35 euros\n")
        check(f"saving in {language}: 35 euros is no number", (True, False),
              (result.returncode != 0, "Months" in result.stdout))


def small_programs(folder):
    def python(name, typed=""):
        return run(folder, [sys.executable, name], typed).stdout.splitlines()

    for day, answer in (("Thursday", "Put the bins out."), ("Sunday", "Nobody comes at the weekend."),
                        ("thursday", "Not today.")):
        check(f"bins: {day}", [f"Which day is it? {answer}"], python("bins.py", day + "\n"))
    check("months", ["Month 1", "Month 2", "Month 3"], python("months.py"))
    check("loop A", ["A 2", "A 3", "A 4", "A 5"], python("loop_a.py"))
    check("loop B", ["B 10", "B 7", "B 4", "B 1"], python("loop_b.py"))
    for name, expected in (("loop_c", ["C 1", "C 2", "C 3"]), ("bins", ["Put the bins out."])):
        subprocess.run(["rustc", "--edition", "2024", name + ".rs"], cwd=folder, check=True)
        check(f"{name} in Rust", expected, run(folder, [str(folder / (name + EXE))]).stdout.splitlines())
    process = subprocess.Popen([sys.executable, "forever.py"], cwd=folder, stdout=subprocess.PIPE, text=True)
    first = [process.stdout.readline().strip() for _ in range(1000)]
    check("forever: still running after 1000 rounds", ("Round 1000", None), (first[-1], process.poll()))
    process.kill()
    process.communicate()


for tool in ("go", "rustc"):
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    aimee(copy)
    saving(copy)
    small_programs(copy)
sys.exit(f"{len(failures)} failed" if failures else 0)
