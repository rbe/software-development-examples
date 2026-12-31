"""`go build -o bin/ ./cmd/...`, `go test ./...` and `python3 -m pytest`, with the folder `collection` beside the programs; then `bin/aimee-import imported samples/*`"""
import os
import shutil
import subprocess
import sys
import tempfile
from importlib.util import find_spec
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
NOTE = "package importer\n\ntype Note struct{ Date, Title, Text string }\n"
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def contains(name, part, text):
    check(name, part, part if part in text else text)


def run(folder, *command):
    result = subprocess.run(command, cwd=folder, capture_output=True, encoding="utf-8", timeout=300,
                            env={**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    return result.returncode, result.stdout + result.stderr


def answer(name):
    return (HERE / "answers" / name).read_text(encoding="utf-8")


def without(text, *parts):
    for part in parts:
        assert part in text, part
        text = text.replace(part, "", 1)
    return text


def package(folder, tests, **files):
    """Test these files alone, as package importer with nothing but the type Note."""
    place = folder / "importer"
    shutil.rmtree(place, ignore_errors=True)
    place.mkdir(parents=True)
    shutil.copy(HERE / "go.mod", folder)
    (place / "importer.go").write_text(NOTE, encoding="utf-8")
    for test in tests:
        shutil.copy(HERE / "importer" / test, place)
    for name, text in files.items():
        (place / f"{name}.go").write_text(text, encoding="utf-8")
    return run(folder, "go", "test", "./importer")[1]


def compiled(folder, **files):
    package(folder, [], **files)
    return run(folder, "go", "build", "./importer")[1]


def as_importer(text):
    """The answer with the right package, and without its second type Note."""
    start = text.index("type Note struct")
    return (text[:start] + text[text.index("}\n", start) + 2:]).replace("package main", "package importer", 1)


def aimee(folder):
    code, output = run(folder, "go", "build", "-o", "bin/", "./cmd/...")
    check("everything compiles", (0, ""), (code, output))
    check("go vet", (0, ""), run(folder, "go", "vet", "./..."))
    check("go test", 0, run(folder, "go", "test", "./...")[0])
    contains("pytest", "40 passed, 3 xfailed", run(folder, sys.executable, "-m", "pytest", "-q")[1])
    (folder / "imported").mkdir()
    command = [str(folder / "bin" / "aimee-import"), "imported", "samples/club.ics", "samples/lists.csv", "samples/beds.md"]
    names = ["2026-05-14-book-club.txt", "2026-06-11-picnic-at-the-river.txt", "2026-04-02-hall-paint.txt",
             "ladder.txt", "2026-03-15-raised-beds-the-plan.txt"]
    check("import", (0, names), (lambda r: (r[0], r[1].splitlines()))(run(folder, *command)))
    check("import again", [name + " (already there)" for name in names], run(folder, *command)[1].splitlines())
    club = (folder / "imported" / names[0]).read_text(encoding="utf-8")
    check("the note", "Book club\n\nVera's kitchen\nBring the book, and something to eat.\n", club)
    contains("search", "Found: 1", run(folder, sys.executable, "aimee.py", "--notes", "imported", "search", "book club")[1])


def changed(folder, name, old, new):
    """Test the importer of the book with one change."""
    path = folder / "importer" / name
    text = path.read_text(encoding="utf-8")
    assert old in text, old
    path.write_text(text.replace(old, new), encoding="utf-8")
    output = run(folder, "go", "test", "./importer")[1]
    path.write_text(text, encoding="utf-8")
    return output


def counter_checks(folder):
    contains("one quote", "slice bounds out of range [1:0]", changed(folder, "markdown.go", "len(value) >= 2", "len(value) > 0"))
    contains("no rule for alarms", '"Dentist" "Reminder"', changed(folder, "ics.go", "inside = value", "event[name] = value"))
    ics = (folder / "importer" / "ics.go").read_text(encoding="utf-8")
    ours = ics[ics.index("func unescape"):]
    theirs = answer("unescape.txt")
    theirs = theirs[theirs.index("func unescape"):]
    contains("bytes and letters", "ics.go:109:21: cannot use value[i] (value of type byte) as rune value", changed(folder, "ics.go", ours, theirs))
    silenced = theirs.replace("WriteRune(next)", "WriteRune(rune(next))").replace("WriteRune(value[i])", "WriteRune(rune(value[i]))")
    contains("silenced", 'got "CafÃ©; roof", want "Café; roof"', changed(folder, "ics.go", ours, silenced))
    name = (folder / "importer" / "name.go").read_text(encoding="utf-8")
    output = changed(folder, "name.go", name, answer("name.txt"))
    contains("FileName by the model", 'got "2026-05-14-Bookclub.txt"', output)
    contains("FileName by the model crashes", "slice bounds out of range [14:12]", output)


def answers(folder):
    markdown = as_importer(answer("markdown.txt"))
    unused = '\t"bufio"\n', '\t"os"\n', '\t"regexp"\n'
    contains("Markdown does not compile", "no new variables on left side of :=", compiled(folder, markdown=markdown))
    repaired = without(markdown, *unused).replace("text := strings.Join", "text = strings.Join")
    output = package(folder, ["md_test.go"], markdown=repaired)
    contains("Markdown refuses everything", "missing closing front matter delimiter", output)
    check("seven red cases", 7, output.count("    --- FAIL"))
    check("the test for refusal is green", False, "TestMarkdownRefuses" in output)
    second = answer("markdown2.txt")
    check("the second round keeps the loop", True, second[second.index("// Rule 1"):second.index("// Rule 7")] in markdown)
    contains("splitFrontMatter", "ok", package(folder, ["split_test.go"], markdown=answer("split.txt")))
    csv = without(as_importer(answer("csv.txt")), '\t"errors"\n', '\t"os"\n', "\tvar headerMap map[string]int\n")
    contains("CSV, first answer", "line 1: missing required columns", package(folder, ["csv_test.go"], csv=csv))
    csv = without(as_importer(answer("csv2.txt")), '\t"errors"\n', '\t"os"\n', 'import "io"\nimport "strconv"\n')
    csv = csv.replace('\t"fmt"\n', '\t"fmt"\n\t"io"\n\t"strconv"\n', 1)
    contains("CSV, second answer", "line 1: invalid date format 'date'", package(folder, ["csv_test.go"], csv=csv))
    strong = answer("ics-sonnet.txt")
    check("ICS, the strong model, compiles", "", compiled(folder, ics=strong))
    check("go vet", (0, ""), run(folder, "go", "vet", "./importer"))
    output = package(folder, ["ics_test.go"], ics=strong)
    contains("only an event without a day is red", '--- FAIL: TestICSRefuses (', output)
    check("one line", ['no day: got [{"" "Bins" ""}], <nil>, want only an error'],
          [line.split(": ", 1)[1] for line in output.splitlines() if line.startswith("    ics_test.go:")])
    check("one red test", 1, output.count("--- FAIL"))
    contains("unfold", "declared and not used: line", compiled(folder, unfold=answer("unfold.txt")))
    output = compiled(folder, property=answer("property.txt"))
    check("property", (True, True), ("undefined: strings" in output, "undefined: idx" in output))
    calendar = folder / "calendar"
    calendar.mkdir()
    (calendar / "main.go").write_text(answer("calendar.txt"), encoding="utf-8")
    contains("the calendar program", "main.go:34:29: cannot use scanner", run(calendar, "go", "build", ".")[1])


def days(folder):
    folder.mkdir()
    values = ["20260514", "20260514T190000", "20260514T190000Z", "20260230"]
    loop = f"\nfor value in {values}:\n    try:\n        print(day_of(value))\n    except ValueError:\n        print('refused')\n"
    (folder / "day.py").write_text(answer("day.py") + loop, encoding="utf-8")
    check("Python", ["2026-05-14"] + ["refused"] * 3, run(folder, sys.executable, "day.py")[1].splitlines())
    items = ", ".join(f'"{value}"' for value in values)
    main = f"\nfunc main() {{\n\tfor _, v := range []string{{{items}}} {{\n\t\tday, err := dayOf(v)\n\t\tprintln(day, err == nil)\n\t}}\n}}\n"
    (folder / "day.go").write_text(answer("day.txt") + main, encoding="utf-8")
    contains("Go refuses", '"fmt" imported and not used', run(folder, "go", "run", "day.go")[1])
    (folder / "day.go").write_text(without(answer("day.txt") + main, '\t"fmt"\n'), encoding="utf-8")
    check("Go, repaired", ["2026-05-14 true"] + [" false"] * 3, run(folder, "go", "run", "day.go")[1].splitlines())
    if shutil.which("rustc") is None:
        print("left out: rustc is missing")
        return
    main = f'\nfn main() {{\n    for v in [{items}] {{\n        println!("{{:?}}", day_of(v));\n    }}\n}}\n'
    for name in ("day1.rs", "day2.rs"):
        (folder / name).write_text(answer(name) + main, encoding="utf-8")
    contains("Rust, first", "use of unresolved module or unlinked crate `chrono`", run(folder, "rustc", "--edition", "2024", "day1.rs")[1])
    contains("Rust, second", "1 warning emitted", run(folder, "rustc", "--edition", "2024", "-o", "day2", "day2.rs")[1])
    output = run(folder, str(folder / "day2"))[1].splitlines()
    check("Rust, second", ['Ok("20260514-05-14")', "Err(", "Err(", "Err("], [output[0]] + [line[:4] for line in output[1:]])


if shutil.which("go") is None or find_spec("pytest") is None:
    print("This test needs Go and pytest.")
    sys.exit(77)
if os.name == "nt":
    print("This test was written for Linux and macOS. It starts programs without the ending .exe.")
    sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary) / "aimee"
    shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("__pycache__", "bin", "collection"))
    shutil.copytree(COLLECTION, folder / "collection")
    aimee(folder)
    counter_checks(folder)
    answers(Path(temporary) / "answers")
    days(Path(temporary) / "days")
print("Failed:", ", ".join(failures) if failures else "nothing")
sys.exit(1 if failures else 0)
