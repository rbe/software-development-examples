"""The checker in Python; and, if Java and tla2tools.jar are there, the models in TLA+.

TLA2TOOLS names the file tla2tools.jar; otherwise it is looked for in this folder."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
failures = []


def check(name, good, detail=""):
    print("ok  " if good else "FAIL", name)
    if not good:
        failures.append(name)
        print(detail)


def run(*command, folder=HERE):
    done = subprocess.run(command, cwd=folder, capture_output=True, text=True, encoding="utf-8")
    return done.stdout + done.stderr


EXPECTED = {
    "first_try.py": ["17 states, a bad one", "5. train receives a receipt"],
    "numbered.py": ["19 states, a bad one", "7. train receives receipt 2", "older text: 17 states, nothing bad"],
    "lazy.py": ["lost: 3 states, nothing bad", "end: 3 states, a bad one", "end: 17 states, nothing bad"],
    "by_chance.py": ["2783 good runs"],
    "growth.py": ["6 texts:   1457 states", "with two trains     2809"],
    "power.py": ["saving: 30 states, a bad one", "5. the power fails", "saving: 23 states, nothing bad"],
}
for name, parts in EXPECTED.items():
    output = run(sys.executable, "-B", name)
    check(name, all(part in output for part in parts), output)

java, jar = shutil.which("java"), Path(os.environ.get("TLA2TOOLS", HERE / "tla2tools.jar"))
if not java or not jar.is_file():
    print("no Java or no tla2tools.jar, so the models in TLA+ were not tried")
    sys.exit(1 if failures else 0)

GOOD = "No error has been found"
# The circle of a violated Delivered varies from run to run, and so does the state where it begins
MODELS = [  # name, configuration, change, what TLC must say
    ("Exchange", "Exchange", None, [GOOD, "55 distinct states"]),
    ("Exchange", "Delivered", None, [GOOD, "55 distinct states"]),
    ("Exchange", "Exchange", ("r = written", "TRUE"), ["NothingLost is violated", "State 6: <Confirm(1)"]),
    ("Exchange", "Exchange", ("IF n > workshop THEN n ELSE workshop", "n"), ["NothingLost is violated", "State 8"]),
    ("Exchange", "Delivered", ("SF_vars", "WF_vars"), ["Delivered was violated", "Back to state "]),
    ("Lock", "Lock", None, ["OnlyOne is violated", "State 5"]),
    ("Peterson", "Peterson", None, [GOOD, "20 distinct states"]),
    ("Peterson", "Peterson", (" \\/ turn = w", ""), ["Deadlock reached"]),
]
for model, configuration, change, parts in MODELS:
    with tempfile.TemporaryDirectory() as folder:
        text = (HERE / f"{model}.tla").read_text(encoding="utf-8")
        if change:
            assert change[0] in text, change
            text = text.replace(*change)
        (Path(folder) / f"{model}.tla").write_text(text, encoding="utf-8")
        shutil.copy(HERE / f"{configuration}.cfg", folder)
        output = run(java, "-XX:+UseParallelGC", "-cp", str(jar.resolve()), "tlc2.TLC",
                     "-config", f"{configuration}.cfg", model, folder=folder)
    check(f"{model} with {configuration}.cfg, change: {change}", all(part in output for part in parts), output)
sys.exit(1 if failures else 0)
