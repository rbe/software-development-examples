# Puts one fault after another into a copy of Aimee and counts how many the tests find.
import subprocess
import sys
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent

# File, text in it, and what the fault makes of that text.
FAULTS = [
    ("text.py", ".casefold()", ""),
    ("index.py", "names & index", "names | index"),
    ("ranking.py", "-hit.score", "hit.score"),
    ("ranking.py", "<= 1]", "<= 2]"),
    ("notes.py", "os.replace(temporary, path)", "pass"),
    ("notes.py", "while path.exists():", "while False:"),
    ("aimee.py", 'if note == "":', "if False:"),
]


def tests_are_green(file, old, new):
    with TemporaryDirectory() as temporary:
        copy = Path(temporary) / "aimee"
        copytree(HERE, copy)
        source = (copy / file).read_text(encoding="utf-8")
        if source.count(old) != 1:
            sys.exit(f"{file} must contain this exactly once: {old}")
        (copy / file).write_text(source.replace(old, new), encoding="utf-8")
        command = [sys.executable, "-m", "pytest", "-q"]
        result = subprocess.run(command, cwd=copy, capture_output=True)
        return result.returncode == 0


def main():
    if not tests_are_green("text.py", "def split", "def split"):
        sys.exit("The tests must be green before the first fault.")
    found = 0
    for file, old, new in FAULTS:
        if tests_are_green(file, old, new):
            print(f"SURVIVED {file}: {old} -> {new}")
        else:
            print(f"found    {file}: {old} -> {new}")
            found += 1
    print(f"{found} of {len(FAULTS)} faults found")


if __name__ == "__main__":
    main()
