"""`python3 aimee.py --notes ../collection find terrace`, and the same with `list`, `words` or `add TEXT...`; `python3 move.py`; `python3 change_all.py FOLDER OLD NEW`; `python3 change.py OLD NEW`, which can lose `notes.txt` on purpose; `python3 ask.py`; `python3 price.py 240 0 -5 "35 euros"`; `python3 title.py FILE...`; `go run title.go FILE...`; `rustc --edition 2024 title.rs` and then `./title FILE...`; in the folder `price`, `go test price.go price_test.go`"""
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
USAGE = "Aimee knows these commands: [--notes FOLDER] add TEXT..., list, find WORD, words"
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, typed=""):
    return subprocess.run(command, cwd=folder, input=typed, capture_output=True, encoding="utf-8", timeout=120,
                          env={**os.environ, "PYTHONUTF8": "1"})


def python(folder, *words, typed=""):
    return run(folder, sys.executable, *words, typed=typed)


def content(folder):
    # Python writes the end of a line on Windows as two bytes
    return {path.name: path.read_bytes().replace(b"\r\n", b"\n") for path in folder.iterdir()}


def reading(folder):
    def aimee(*words):
        return python(folder, "aimee.py", "--notes", "collection", *words)

    lines = aimee("list").stdout.splitlines()
    check("list: all notes in order", (40, "1 2026-01-06-heating.txt: Heating", "40 2026-08-30-bins.txt: Bins"),
          (len(lines), lines[0], lines[-1]))
    terrace = ["2026-01-25-winter-terrace.txt: Terrace in winter", "2026-05-23-terrace-boards.txt: Terrace boards",
               "2026-06-11-roof-cafe.txt: Café on the roof", "Found: 3"]
    check("find terrace", terrace, aimee("find", "terrace").stdout.splitlines())
    check("find STRASSE", "2026-05-09-strasse.txt: Baustelle", aimee("find", "STRASSE").stdout.splitlines()[0])
    check("find banana", ["Found: 0"], aimee("find", "banana").stdout.splitlines())
    check("words", ["99 the", "25 in"], aimee("words").stdout.splitlines()[:2])
    for words in (["find", "the drill"], ["find", "?"]):
        check(f"refuses {words}", "I can look for one word at a time.", aimee(*words).stderr.strip())

    shutil.copy(folder / "guests.txt", folder / "collection")
    result = aimee("find", "terrace")
    check("one unreadable note does not stop the search", terrace, result.stdout.splitlines())
    check("and is reported", True, result.stderr.startswith("Skipped: guests.txt: 'utf-8' codec can't decode"))
    (folder / "collection" / "guests.txt").unlink()


def failing(folder):
    for words in ([], ["--notes"], ["lsit"], ["list", "--notes", "collection"]):
        result = python(folder, "aimee.py", *words)
        check(f"wrong command {words}", (1, USAGE), (result.returncode, result.stderr.strip()))
    missing = "I cannot find the folder {}. Make it with mkdir, or name another one with --notes."
    check("no folder", missing.format("notes"), python(folder, "aimee.py", "list").stderr.strip())
    result = python(folder, "aimee.py", "--notes", "colection", "add")
    check("add: a missing folder shows before the question", ("", missing.format("colection")), (result.stdout, result.stderr.strip()))
    check("no folder was made", False, (folder / "colection").exists())
    result = python(folder, "aimee.py", "--notes", "notes.txt", "list")
    check("a file is no folder", (1, True), (result.returncode, result.stderr.startswith("That did not work: ")))
    result = python(folder, "aimee.py", "--notes", "collection", "add")
    check("end of input", (1, "The input ended. Nothing was saved."), (result.returncode, result.stderr.strip()))


def moving(folder):
    before = (folder / "notes.txt").read_bytes()
    names = ["the-bike-lock-code-is-in-the.txt", "2026-05-04-müller-repairs-the-stove.txt", "2026-03-02-café-by-the-station.txt",
             "2026-05-11-müller-called-comes-on.txt", "2026-04-20-die-strasse-zum-bahnhof.txt", "2026-04-27-sam-says-i-need.txt",
             "2025-12-28-buy-a-new-calendar.txt", "drill-bits-are-in-the-red-tin.txt"]
    check("move.py", names, python(folder, "move.py").stdout.splitlines())
    check("move.py: every line has arrived", sorted(before.decode("utf-8").splitlines()),
          sorted(path.read_text(encoding="utf-8").strip() for path in (folder / "notes").iterdir()))
    check("move.py: notes.txt is unchanged", before, (folder / "notes.txt").read_bytes())
    check("move.py: not twice", "The folder notes is not empty. Nothing was moved.", python(folder, "move.py").stderr.strip())

    today = date.today()
    for text, name in (("Jana likes tulips.", f"{today}-jana-likes-tulips.txt"), ("Jana likes tulips.", f"{today}-jana-likes-tulips-2.txt"),
                       ("2027-01-07 Call the plumber.", "2027-01-07-call-the-plumber.txt"), ("../../etc/passwd", f"{today}-etc-passwd.txt")):
        check(f"add {text}", f"Noted in {name}", python(folder, "aimee.py", "add", text).stdout.splitlines()[0])
        check("  the file", text + "\n", (folder / "notes" / name).read_text(encoding="utf-8"))
    check("add: the number", "Notes so far: 13", python(folder, "aimee.py", "add", "Tea").stdout.splitlines()[1])
    check("add: refuses an empty note", "A note needs some text. Nothing was saved.", python(folder, "aimee.py", "add", " ").stderr.strip())


def interrupted(folder):
    # change.py with a stop at line 4: by Ctrl and C, and as if the plug had been pulled
    original = (folder / "notes.txt").read_text(encoding="utf-8")
    source = (folder / "change.py").read_text(encoding="utf-8")
    first_four = "".join(original.replace("blue", "green").splitlines(keepends=True)[:4])
    for name, stop, left in (("Ctrl and C", "raise KeyboardInterrupt", first_four), ("no power", "os._exit(1)", "")):
        (folder / "stopped.py").write_text("import os\n" + source.replace("time.sleep(1)", f"if number == 4: {stop}"), encoding="utf-8")
        python(folder, "stopped.py", "blue", "green")
        check(f"change.py, {name}: what is left", left, (folder / "notes.txt").read_text(encoding="utf-8"))
        (folder / "notes.txt").write_text(original, encoding="utf-8")

    # save() with a stop at three places
    module = (folder / "notes.py").read_text(encoding="utf-8")
    dentist, car = "2026-01-19-dentist.txt", "2026-04-25-car.txt"
    old = content(folder / "collection")
    new = {name: text.replace(b"Mill Street", b"Station Road") for name, text in old.items()}
    command = ("change_all.py", "practice", "Mill Street", "Station Road")
    for place, line, switched, left in (("after write", "            file.write(text)\n", False, b""),
                                        ("before replace", "            os.fsync(file.fileno())\n", False, new[dentist]),
                                        ("after replace", "        os.replace(temporary, path)\n", True, None)):
        assert line in module
        shutil.copytree(folder / "collection", folder / "practice")
        indent = line[:len(line) - len(line.lstrip())]
        (folder / "notes.py").write_text(module.replace(line, line + indent + "os._exit(1)\n"), encoding="utf-8")
        python(folder, *command)
        found = content(folder / "practice")
        check(f"save stopped {place}: the temporary file", left, found.pop(dentist + ".tmp", None))
        check(f"save stopped {place}: the notes", {**old, dentist: (new if switched else old)[dentist]}, found)
        (folder / "notes.py").write_text(module, encoding="utf-8")
        python(folder, *command)
        check("  a second run finishes the work", new, content(folder / "practice"))
        shutil.rmtree(folder / "practice")

    shutil.copytree(folder / "collection", folder / "practice")
    check("change_all.py", [f"Changed: {dentist}", f"Changed: {car}"], python(folder, *command).stdout.splitlines())
    check("change_all.py: nothing left to do", "", python(folder, *command).stdout)
    shutil.copy(folder / "guests.txt", folder / "practice")
    before = content(folder / "practice")
    result = python(folder, "change_all.py", "practice", "Station Road", "Mill Street")
    check("change_all.py refuses a folder it cannot read completely", (True, before),
          (result.stderr.startswith("Nothing was changed."), content(folder / "practice")))


def small_programs(folder):
    result = python(folder, "ask.py", typed="35 euros\n240\n")
    check("ask.py", "Price in euros: Please type a whole number, such as 240.\nPrice in euros: Price: 240\n", result.stdout)
    result = python(folder, "price.py", "240", "0", "-5", "35 euros")
    check("price.py: 0 is a price", ("Price: 240\nPrice: 0\n", "Not a price: -5\nNot a price: 35 euros\n"), (result.stdout, result.stderr))
    for text, last in (("-5", "price.PriceError: a price cannot be -5"), ("35 euros", "ValueError: invalid literal for int() with base 10: '35 euros'")):
        result = python(folder, "-c", f"from price import parse_price; parse_price({text!r})")
        check(f"parse_price raises for {text}", last, result.stderr.splitlines()[-1])
    go_test = ("go", "test", "price.go", "price_test.go")
    check("price.go: the test complains about the start file", True, run(folder / "price", *go_test).returncode != 0)
    shutil.copy(folder / "price" / "solution" / "price.go", folder / "price")
    check("price.go: the solution passes", 0, run(folder / "price", *go_test).returncode)
    result = python(folder, "ask.py")
    check("ask.py: end of input", (1, "No price, nothing to calculate."), (result.returncode, result.stderr.strip()))

    program = "title.exe" if os.name == "nt" else "title"
    subprocess.run(["rustc", "--edition", "2024", "title.rs"], cwd=folder, check=True)
    files = ("collection/2026-08-30-bins.txt", "guests.txt", "nope.txt", "collection/2026-02-28-tax.txt")
    for command in ((sys.executable, "title.py"), ("go", "run", "title.go"), (str(folder / program),)):
        result = run(folder, *command, *files)
        reports = result.stderr.splitlines()
        name = Path(command[-1]).name
        check(f"{name}: titles", ["Bins", "Tax papers"], result.stdout.splitlines())
        check(f"{name}: two reports", [True, True],
              ["Skipped:" in line and path in line for line, path in zip(reports, files[1:3])])


for tool in ("go", "rustc"):
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    shutil.copytree(COLLECTION, copy / "collection")
    reading(copy)
    failing(copy)
    interrupted(copy)
    moving(copy)
    small_programs(copy)
sys.exit(f"{len(failures)} failed" if failures else 0)
