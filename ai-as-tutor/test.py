"""`python3 aimee.py` as before; `python3 tasks.py`, which fails on purpose; `python3 shorten.py`; `go run shorten.go`; `rustc --edition 2024 shorten.rs` and then `./shorten`"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXE = ".exe" if os.name == "nt" else ""
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command):
    """Bytes, because the Go program cuts a character in half."""
    result = subprocess.run(command, cwd=folder, capture_output=True, timeout=60,
                            env={**os.environ, "PYTHONUTF8": "1"})
    return result.returncode, result.stdout.replace(b"\r\n", b"\n"), result.stderr.decode("utf-8")


def python(folder, *words):
    return run(folder, sys.executable, *words)


def claims_about_aimee(folder):
    """What the AI models said about Aimee, and what is true."""
    code = "\n".join([
        "import string",
        "from aimee import clean_word, find",
        "print(clean_word('mother-in-law!'), clean_word('-mother-in-law!'), '-' in string.punctuation)",
        "print(find(['Hello, world!', 'Good morning, everyone'], 'hello world'))",
        "print(find(['A man, a plan, a canal: Panama!', 'race a car'], 'race a car'))",
        "print(find(['Python is great!', 'Python is awesome'], 'python'))",
        "print(find(['Lent the drill, then the other drill.'], 'DRILL'))",
    ])
    check("clean_word and find", ["mother-in-law mother-in-law True", "[]", "[]", "['Python is great!', 'Python is awesome']",
                                  "['Lent the drill, then the other drill.']"],
          python(folder, "-c", code)[1].decode().splitlines())
    note = "The soup recipe is from my mother-in-law."
    check("add", f"Noted: {note}\nNotes so far: 21\n".encode(), python(folder, "aimee.py", "add", *note.split())[1])
    for word, expected in (("mother", "Found: 0\n"), ("motherinlaw", "Found: 0\n"), ("mother-in-law", note + "\nFound: 1\n")):
        check(f"find {word}", expected.encode(), python(folder, "aimee.py", "find", word)[1])
    (folder / "notes.txt").rename(folder / "aside.txt")
    status, output, errors = python(folder, "aimee.py", "list")
    check("list without notes.txt", (1, b"", True), (status, output, "FileNotFoundError" in errors))


def tasks(folder):
    status, output, errors = python(folder, "tasks.py")
    check("tasks.py fails", (1, b"", "AttributeError: 'NoneType' object has no attribute 'append'"),
          (status, output, errors.splitlines()[-1]))
    faulty = (folder / "tasks.py").read_text(encoding="utf-8")
    line = "        tasks = tasks.append(part.strip())\n"

    def variant(new):
        assert line in faulty
        (folder / "variant.py").write_text(faulty.replace(line, new), encoding="utf-8")
        return python(folder, "variant.py")

    show = '        print("part:", part, "tasks:", tasks)\n'
    check("with print", b"part: shelf tasks: []\npart:  vet tasks: None\n", variant(show + line)[1])
    condition = "        if part is not None and part.strip():\n    "
    check("the condition alone does not help", 1, variant(condition + line)[0])
    repaired = line.replace("tasks = ", "")
    check("the repair alone does", b"['shelf', 'vet', 'soup']\n", variant(repaired)[1])
    check("both together too", b"['shelf', 'vet', 'soup']\n", variant(condition + repaired)[1])


def three_languages(folder):
    first = "The soup need...\nBuy milk\n".encode()
    check("shorten in Python", (0, first + "Café...\nBuy mil...\n".encode()), python(folder, "shorten.py")[:2])
    status, output, errors = run(folder, "go", "run", "shorten.go")
    check("shorten in Go", (1, first + b"Caf\xc3...\n", True), (status, output, "slice bounds out of range [:-1]" in errors))
    run(folder, "rustc", "--edition", "2024", "shorten.rs")
    status, output, errors = run(folder, str(folder / ("shorten" + EXE)))
    check("shorten in Rust", (True, first + "Café...\n".encode(), True),
          (status != 0, output, "attempt to subtract with overflow" in errors))


def translations_as_they_came(folder):
    """The two mistakes of the AI, put back into the programs."""
    go = (folder / "shorten.go").read_text(encoding="utf-8").replace("text string, length", "text, length")
    (folder / "shorten.go").write_text(go, encoding="utf-8")
    check("Go refuses", True, "8:9: invalid argument: text (variable of type int) for built-in len" in run(folder, "go", "run", "shorten.go")[2])
    rust = (folder / "shorten.rs").read_text(encoding="utf-8").replace("::<String>", "")
    (folder / "shorten.rs").write_text(rust, encoding="utf-8")
    check("Rust refuses", True, "error[E0283]: type annotations needed" in run(folder, "rustc", "--edition", "2024", "shorten.rs")[2])


for tool in ("go", "rustc"):
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    claims_about_aimee(copy)
    tasks(copy)
    three_languages(copy)
    translations_as_they_came(copy)
sys.exit(f"{len(failures)} failed" if failures else 0)
