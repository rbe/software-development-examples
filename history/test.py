"""`mean.py`, also with a card that carries a point; `deck.py`; `mean.f`, `mean.cob` and `mean.bas` where gfortran, cobc and bwbasic are installed"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
failures = []
DECK = """picked up from the floor:
         REAL T, SUM
         WRITE (6, 30) SUM / 5.0
         DO 10 I = 1, 5
      10 SUM = SUM + T
sorted, and as before: True
"""


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command, stdin=""):
    return subprocess.run(command, cwd=folder, input=stdin, capture_output=True, encoding="utf-8", timeout=60,
                          env={**os.environ, "PYTHONUTF8": "1"})


with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    cards = (copy / "cards.txt").read_text(encoding="utf-8")
    pointed = cards.replace("215", "21.5")
    check("mean.py", "average 19.4\n", run(copy, sys.executable, "mean.py").stdout)
    check("deck.py", DECK, run(copy, sys.executable, "deck.py").stdout)
    if shutil.which("gfortran"):
        run(copy, "gfortran", "-std=legacy", "-o", "mean-f.exe", "mean.f")
        check("mean.f", " AVERAGE  19.4\n", run(copy, str(copy / "mean-f.exe"), stdin=cards).stdout)
        check("mean.f with a point", " AVERAGE  19.3\n", run(copy, str(copy / "mean-f.exe"), stdin=pointed).stdout)
    if shutil.which("cobc"):
        run(copy, "cobc", "-x", "-o", "mean-cob.exe", "mean.cob")
        check("mean.cob", "AVERAGE 19.4\n", run(copy, str(copy / "mean-cob.exe")).stdout)
        (copy / "cards.txt").write_text(pointed, encoding="utf-8")
        check("mean.cob with a point", "AVERAGE 25.9\n", run(copy, str(copy / "mean-cob.exe")).stdout)
        (copy / "cards.txt").write_text(cards, encoding="utf-8")
    if shutil.which("bwbasic"):
        check("mean.bas", True, "AVERAGE 19.4" in run(copy, "bwbasic", "mean.bas").stdout)
    for tool, program in (("gfortran", "mean.f"), ("cobc", "mean.cob"), ("bwbasic", "mean.bas")):
        if not shutil.which(tool):
            print(f"left out: {program}, because {tool} is missing")
    (copy / "cards.txt").write_text(pointed, encoding="utf-8")
    check("mean.py refuses the point", True, "invalid literal for int()" in run(copy, sys.executable, "mean.py").stderr)
sys.exit(f"{len(failures)} failed" if failures else 0)
