"""The programs of the chapter; each broken version must stop at the sentence that is no longer true."""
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
    return done.returncode, done.stdout, done.stderr


def python(name, folder=HERE):
    return run(sys.executable, "-B", name, folder=folder)


def broken(old, new, expected):
    text = (HERE / "checked.py").read_text(encoding="utf-8")
    assert text.count(old) == 1, old
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "checked.py").write_text(text.replace(old, new), encoding="utf-8")
        code, _, error = python("checked.py", folder)
    check(f"{new.strip()!r} stops at {expected!r}", code == 1 and f"AssertionError: {expected}" in error, error)


EXPECTED = {
    "cloakroom.py": "212 4\n207 1\n220 7\n230 None\n",
    "checked.py": "13728 calls, every sentence was true\n",
    "sorting.py": "[2, 2, 4, 5]\n",
    "flag.py": "['red', 'red', 'red', 'white', 'white', 'blue', 'blue']\n",
}
for name, expected in EXPECTED.items():
    code, output, error = python(name)
    check(name, code == 0 and output == expected, output + error)
code, output, error = python("every_place.py")
check("every_place.py", output.endswith("10 coats, not found: [0, 3, 6, 9]\n"), output + error)

broken("low = middle + 1", "low = middle", "the gap must shrink")
broken("high = len(numbers)\n", "high = len(numbers) - 1\n", "after: right")

sys.path.insert(0, str(HERE))
from search import find  # noqa: E402
tags = [203, 207, 208, 211, 212, 214, 219, 220, 226, 231]
check("search.py finds every coat", [find(tags, tag) for tag in tags] == list(range(10)))
check("search.py finds no other", all(find(tags, tag) is None for tag in range(200, 235) if tag not in tags))

rustc = shutil.which("rustc")
if rustc:
    with tempfile.TemporaryDirectory() as folder:
        program = str(Path(folder) / "search.exe")
        run(rustc, "--edition", "2024", "-o", program, "search.rs")
        code, output, error = run(program)
        check("search.rs stops at the list that is not in order",
              code == 101 and output == "214 at 5\n999 at 10\n" and "before: in order" in error, output + error)
        run(rustc, "-O", "--edition", "2024", "-o", program, "search.rs")
        code, output, error = run(program)
        check("search.rs with -O does not check", code == 0 and output.endswith("214 at 2\n"), output + error)
else:
    print("no rustc, so search.rs was not tried")
sys.exit(1 if failures else 0)
