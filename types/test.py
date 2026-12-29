"""`mypy --strict aimee.py`; `python3 aimee.py --notes ../collection search terrace`; `python3 poster.py`; `rustc --edition 2024 entry.rs` and then `./entry`, likewise `largest.rs`, `label.rs`, `page.rs`, `parcel.rs`, `typo.rs`; `go run label.go`; `go run kind.go`; `python3 typo.py Bins`; `go run typo.go Bins`; `go run latest.go`; `python3 upcoming.py`; `cc maybe.c -o maybe` and then `./maybe`. Wrong on purpose: `poster_typed.py`, `poster.rs`, `weak.c`, `infer.rs`, `null.go`, `null.rs`, `null.kt`, `first.py`, `label.py`"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
LONG = "Where the spare key is hidden"
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command):
    return subprocess.run(command, cwd=folder, capture_output=True, encoding="utf-8", timeout=120,
                          env={**os.environ, "PYTHONUTF8": "1", "NO_COLOR": "1"})


def python(folder, *words):
    return run(folder, sys.executable, *words)


def rust(folder, name, *words):
    # Builds the program and returns what it prints.
    program = folder / (name + (".exe" if os.name == "nt" else ""))
    result = run(folder, "rustc", "--edition", "2024", name + ".rs")
    check(f"{name}.rs is built", 0, result.returncode)
    return run(folder, str(program), *words).stdout.splitlines() if result.returncode == 0 else []


def refused(folder, name, *messages):
    # The compiler must refuse the program with these messages.
    result = run(folder, "rustc", "--edition", "2024", name)
    check(f"{name} is refused: {messages}", (True, True),
          (result.returncode != 0, all(message in result.stderr for message in messages)))


def change(folder, old_name, new_name, old, new):
    text = (folder / old_name).read_text(encoding="utf-8")
    check(f"{old_name} contains {old.strip()!r}", True, old in text)
    (folder / new_name).write_text(text.replace(old, new), encoding="utf-8")


def aimee(folder):
    def search(*words):
        return python(folder, "aimee.py", "--notes", "collection", "search", *words).stdout.splitlines()

    check("search terrace", ["2026-01-25-winter-terrace.txt: Terrace in winter", "2026-05-23-terrace-boards.txt: Terrace boards",
                             "2026-06-11-roof-cafe.txt: Café on the roof", "Found: 3"], search("Terrace?"))
    lines = python(folder, "aimee.py", "--notes", "collection", "list").stdout.splitlines()
    check("list: forty notes, no document", (40, "3 2026-01-19-dentist.txt: Dentist", False),
          (len(lines), lines[2], any("(document)" in line for line in lines)))

    practice = folder / "practice"
    practice.mkdir()
    (practice / "lease.txt").write_text("Lease\n\nTwo months' notice.\n", encoding="utf-8")
    shutil.copy(folder / "collection/2026-08-30-bins.txt", practice)
    check("list: a note and a document", ["1 2026-08-30-bins.txt: Bins", "2 lease.txt: Lease (document)"],
          python(folder, "aimee.py", "--notes", "practice", "list").stdout.splitlines())
    result = python(folder, "aimee.py", "--notes", "practice", "add", "2026-05-14 Beer garden.")
    check("add with a date", "Noted in 2026-05-14-beer-garden.txt", result.stdout.splitlines()[0])

    sys.path.insert(0, str(folder))
    from datetime import date
    from model import Document, Hit, Note
    from notes import date_of, entry_of
    check("dates", [date(2026, 5, 14), None, None, None],
          [date_of(text) for text in ("2026-05-14 Beer garden", "2026-02-30 hello", "Bins", "")])
    check("a note", Note("2026-08-30-bins.txt", date(2026, 8, 30), "Bins", "Bins\n"), entry_of("2026-08-30-bins.txt", "Bins\n"))
    check("a document", Document("lease.txt", "Lease", "Lease\n"), entry_of("lease.txt", "Lease\n"))
    hit = Hit(source="a.txt", score=1.0, excerpt="A")
    for name, action, error in (("without a source", lambda: Hit(score=1.0, excerpt="A"), TypeError),
                                ("with an empty source", lambda: Hit(source="", score=1.0, excerpt="A"), ValueError),
                                ("changed later", lambda: setattr(hit, "source", ""), AttributeError)):
        try:
            action()
            found = None
        except Exception as problem:
            found = problem
        check(f"a hit {name}", True, isinstance(found, error))


def mypy(folder):
    def says(name, *words):
        return run(folder, "mypy", *words, name).stdout

    check("mypy: aimee.py", "Success: no issues found in 1 source file", says("aimee.py", "--strict").strip())
    check("mypy: poster_typed.py", 2, says("poster_typed.py", "--strict").count("[arg-type]"))
    check("mypy: first.py", True, 'first.py:11: error: "int" has no attribute "upper"' in says("first.py", "--strict"))
    check("mypy: upcoming.py", "Success: no issues found in 1 source file", says("upcoming.py", "--strict").strip())
    change(folder, "upcoming.py", "unchecked.py", "if day is not None and day >= today:", "if True:")
    check("mypy: upcoming.py without the check", True, 'incompatible type "date | None"; expected "date"' in says("unchecked.py", "--strict"))
    check("mypy: label.py", True, 'incompatible type "str"; expected "Titled"' in says("label.py", "--strict"))
    for old, new, message in (
            ("build(notes), wanted)", 'build(notes), "terrace")', 'incompatible type "str"; expected "list[str]"'),
            ("source=name, ", "", 'Missing positional argument "source"'),
            ("date_of(note) is None", "date_of(note).year < 2000", 'Item "None" of "date | None" has no attribute "year"'),
            ("date_of(note) is None", 'date_of(note) == ""', "Success")):
        change(folder, "aimee.py", "changed.py", old, new)
        check(f"mypy: {message}", True, message in says("changed.py", "--strict"))


def examples(folder):
    check("poster.py", ["2026-07-18", "When: Summer party"], python(folder, "poster.py").stdout.splitlines())
    result = python(folder, "poster_typed.py")
    check("poster_typed.py", ("When: Summer party\n", True), (result.stdout, "no attribute 'upper'" in result.stderr))
    refused(folder, "poster.rs", "arguments to this function are incorrect", "swap these arguments")
    subprocess.run(["cc", "weak.c", "-o", "weak"], cwd=folder, check=True, capture_output=True)
    check("weak.c", ["35", "5"], run(folder, str(folder / "weak")).stdout.splitlines())
    subprocess.run(["cc", "maybe.c", "-o", "maybe"], cwd=folder, check=True, capture_output=True)
    check("maybe.c", ["Ladder", "no note yet"], run(folder, str(folder / "maybe")).stdout.splitlines())
    check("35 + 1 in Python", True, "can only concatenate str" in python(folder, "-c", 'print("35" + 1)').stderr)
    refused(folder, "infer.rs", "expected `&str`, found integer")
    check("entry.rs", ["2026-08-30: Bins", "document: Lease"], rust(folder, "entry"))
    change(folder, "entry.rs", "photo.rs", "    Document { title: String },\n",
           "    Document { title: String },\n    Photo { place: String },\n")
    refused(folder, "photo.rs", "`&Entry::Photo { .. }` not covered")
    check("kind.go", "0 1 7", run(folder, "go", "run", "kind.go").stdout.strip())
    result = run(folder, "go", "run", "null.go")
    reason = "nil pointer dereference"
    # Go 1.27 on Windows sometimes stops with another report of the same fault
    found = reason if reason in result.stderr or os.name == "nt" and result.returncode != 0 else result.stderr
    check("null.go", ("Bins\n", reason), (result.stdout, found))
    refused(folder, "null.rs", "no field `title` on type `Option<&Note>`")
    check("latest.go", "no note yet", run(folder, "go", "run", "latest.go").stdout.strip())
    change(folder, "latest.go", "single.go", "if note, ok := latest(nil); ok {", "if note := latest(nil); true {")
    check("latest.go with one value", True, "assignment mismatch" in run(folder, "go", "run", "single.go").stderr)
    check("upcoming.py", ["in 11 days: Birthday"], python(folder, "upcoming.py").stdout.splitlines())
    check("largest.rs", ["Some(240)", 'Some("terrace")'], rust(folder, "largest"))
    change(folder, "largest.rs", "bare.rs", "<T: Ord>", "<T>")
    refused(folder, "bare.rs", "binary operation `>` cannot be applied to type `&T`")
    labels = ["[ Bins (2026-08-30) ]", "[ Lease ]"]
    check("label.rs", labels, rust(folder, "label"))
    check("label.go", labels, run(folder, "go", "run", "label.go").stdout.splitlines())
    check("page.rs", ["<p>Bins &lt;b&gt;today&lt;/b&gt;</p>"], rust(folder, "page"))
    change(folder, "page.rs", "raw.rs", "show(&page::escape(title))", "show(title)")
    refused(folder, "raw.rs", "expected `&Html`, found `&str`")
    change(folder, "page.rs", "forged.rs", "&page::escape(title)", "&page::Html(title.to_string())")
    refused(folder, "forged.rs", "constructor `Html` is private")
    check("parcel.rs", ["Your parcel is on the way.", "Delivered, signed by Mia.", "Please ring at Tarek's door."], rust(folder, "parcel"))


def kotlin(folder):
    # Kotlin is needed for two small programs only. On Windows, the compiler is a batch file.
    compiler = shutil.which("kotlinc")
    if compiler is None or shutil.which("java") is None:
        print("left out: null.kt and latest.kt, because Kotlin or Java is missing")
        return
    result = run(folder, compiler, "null.kt", "-d", "null.jar")
    check("null.kt is refused", (True, True), (result.returncode != 0, "nullable" in result.stderr))
    run(folder, compiler, "latest.kt", "-include-runtime", "-d", "latest.jar")
    check("latest.kt", ["Bins", "no note yet"], run(folder, "java", "-jar", "latest.jar").stdout.splitlines())


def typo(folder):
    check("typo.py", ["Bins"], python(folder, "typo.py", "Bins").stdout.splitlines())
    check("typo.go", ["Bins"], run(folder, "go", "run", "typo.go", "Bins").stdout.splitlines())
    check("typo.rs", ["Where the spare key ..."], rust(folder, "typo", LONG))
    change(folder, "typo.py", "typo.py", "title[:20]", "titel[:20]")
    change(folder, "typo.go", "typo.go", "Title[:20]", "Titel[:20]")
    change(folder, "typo.rs", "typo.rs", "title[..20]", "titel[..20]")
    check("typo in Python, short title", ["Bins"], python(folder, "typo.py", "Bins").stdout.splitlines())
    check("typo in Python, long title", True, "no attribute 'titel'" in python(folder, "typo.py", LONG).stderr)
    check("typo in Go", True, "note.Titel undefined" in run(folder, "go", "run", "typo.go", "Bins").stderr)
    refused(folder, "typo.rs", "no field `titel`")
    if shutil.which("mypy"):
        check("typo, mypy", True, "Success" in run(folder, "mypy", "typo.py").stdout)
        change(folder, "typo.py", "typo.py", "def show(note):", "def show(note: Note) -> None:")
        check("typo, mypy with a hint", True, '"Note" has no attribute "titel"' in run(folder, "mypy", "typo.py").stdout)


for tool in ("go", "rustc", "cc"):
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    shutil.copytree(COLLECTION, copy / "collection")
    aimee(copy)
    examples(copy)
    kotlin(copy)
    typo(copy)
    if shutil.which("mypy"):
        mypy(copy)
    else:
        print("left out: the checks with mypy, because it is missing")
sys.exit(f"{len(failures)} failed" if failures else 0)
