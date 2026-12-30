"""The proofs of the chapter must be accepted, and every broken version must be refused.

DAFNY and LEAN name the programs; otherwise they are looked for in the path."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
dafny = shutil.which(os.environ.get("DAFNY", "dafny"))
lean = shutil.which(os.environ.get("LEAN", "lean"))
failures = []


def check(name, good, detail=""):
    print("ok  " if good else "FAIL", name)
    if not good:
        failures.append(name)
        print(detail)


def run(*command, folder=HERE):
    done = subprocess.run(command, cwd=folder, capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout + done.stderr


def changed(program, words, name, old, new, expected):
    text = (HERE / name).read_text(encoding="utf-8")
    assert old in text, old
    with tempfile.TemporaryDirectory() as folder:
        shutil.copy(HERE / "sum.dfy", folder)
        (Path(folder) / name).write_text(text.replace(old, new), encoding="utf-8")
        code, output = run(program, *words, name, folder=folder)
    check(f"{name}, broken: {new.strip()!r}", code != 0 and expected in output, output)


if not dafny and not lean:
    print("neither Dafny nor Lean is installed")
    sys.exit(77)

if dafny:
    for name in ("larger.dfy", "search.dfy", "overflow.dfy", "lazy.dfy", "fair.dfy", "trick.dfy"):
        code, output = run(dafny, "verify", name)
        check(name, code == 0 and ", 0 errors" in output, output)
    changed(dafny, ["verify"], "larger.dfy", "a > b", "a < b", "a postcondition could not be proved")
    changed(dafny, ["verify"], "search.dfy", "middle + 1", "middle", "cannot prove termination")
    changed(dafny, ["verify"], "search.dfy", "    invariant forall i :: high <= i < |numbers| ==> numbers[i] >= wanted\n", "",
            "a postcondition could not be proved")
    changed(dafny, ["verify"], "search.dfy", "var high := |numbers|;", "var high := |numbers| - 1;",
            "this loop invariant could not be proved on entry")
    changed(dafny, ["verify"], "overflow.dfy", "low + (high - low) / 2", "(low + high) / 2",
            "might violate newtype constraint for 'int32'")
    code, output = run(dafny, "audit", "trick.dfy")
    check("the auditor finds the trick", "1 findings" in output, output)
    with tempfile.TemporaryDirectory() as folder:  # Dafny writes its translation beside the program
        for name in ("sum.dfy", "lazy.dfy", "fair.dfy", "search.dfy"):
            shutil.copy(HERE / name, folder)
        for name, line in (("search.dfy", "219 is at 6"), ("lazy.dfy", "[10000, 0, 0]"),
                           ("fair.dfy", "[3334, 3333, 3333]")):
            code, output = run(dafny, "run", "--target", "py", name, folder=folder)
            check(f"{name} runs", code == 0 and line in output, output)
else:
    print("no Dafny, so its proofs were not tried")

if lean:
    code, output = run(lean, "Reverse.lean")
    check("Reverse.lean", code == 0 and output.strip() == "[4, 1, 2]", output)
    changed(lean, [], "Reverse.lean", "simp [turn, turn_append, known]", "rfl", "Tactic `rfl` failed")
else:
    print("no Lean, so its proof was not tried")
sys.exit(1 if failures else 0)
