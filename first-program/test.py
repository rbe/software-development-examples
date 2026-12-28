"""`python3 aimee.py`, `go run aimee.go`, or `rustc --edition 2024 aimee.rs` and then `./aimee`"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXE = ".exe" if os.name == "nt" else ""
NOTE = "Café: the main valve is behind the washing machine."
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def first_program(folder):
    subprocess.run(["go", "build", "-o", "aimee-go" + EXE, "aimee.go"], cwd=folder, check=True)
    subprocess.run(["rustc", "--edition", "2024", "aimee.rs"], cwd=folder, check=True)
    programs = {
        "Python": [sys.executable, "aimee.py"],
        "Go": [str(folder / ("aimee-go" + EXE))],
        "Rust": [str(folder / ("aimee" + EXE))],
    }
    notes = folder / "notes.txt"
    # Python reads the keyboard in the encoding of the system, but a pipe needs to be told
    environment = {**os.environ, "PYTHONUTF8": "1"}
    question = "What should I remember?\n> "
    for language, command in programs.items():
        def run(text):
            return subprocess.run(command, cwd=folder, input=text.encode(), capture_output=True, env=environment)

        def stored():
            return notes.read_text(encoding="utf-8").splitlines()

        notes.write_text("An old note\n", encoding="utf-8")
        output = run(NOTE + os.linesep).stdout.decode().replace("\r\n", "\n")
        check(f"{language}: asks and confirms", f"{question}Noted: {NOTE}\n", output)
        check(f"{language}: adds the note and keeps the old one", ["An old note", NOTE], stored())
        run(os.linesep)
        check(f"{language}: only Enter adds an empty line", ["An old note", NOTE, ""], stored())
        ended = run("")
        # The book shows this difference in the exercise
        lines = 3 if language == "Python" else 4
        check(f"{language}: end of input", (lines, language == "Python"), (len(stored()), ended.returncode != 0))
        notes.unlink()
        run(NOTE + os.linesep)
        check(f"{language}: creates the file", [NOTE], stored())


for tool in ("go", "rustc"):
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    first_program(copy)
sys.exit(f"{len(failures)} failed" if failures else 0)
