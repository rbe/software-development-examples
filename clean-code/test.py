"""With the folder `collection` beside the programs: `python3 -m pytest`, and `python3 compare.py ranking_messy` to compare `ranking.py` with the messy version; in `overview`: `python3 -m pytest`; in `languages`: `go run count.go`"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
VERSIONS = ["ranking_messy.py", "steps/step1_names.py", "steps/step2_delete.py", "steps/step3_correct.py", "ranking.py",
            "ranking_deep.py", "ranking_chopped.py"]
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command):
    return subprocess.run(command, cwd=folder, capture_output=True, encoding="utf-8", timeout=120,
                          env={**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"})


def pytest(folder, *words):
    """The last line of pytest without the time, and the names of the tests that failed."""
    lines = run(folder, sys.executable, "-m", "pytest", "-q", *words).stdout.splitlines()
    return lines[-1].split(" in ")[0], [line.split(" - ")[0][7:] for line in lines if line.startswith("FAILED ")]


def compare(folder, old="ranking_messy"):
    return run(folder, sys.executable, "compare.py", old).stdout.splitlines()[-1]


def aimee(folder):
    final = (folder / "ranking.py").read_text(encoding="utf-8")
    same = "5150 searches, 0 different"
    for version in VERSIONS[:5]:
        text = final if version == "ranking.py" else (folder / version).read_text(encoding="utf-8")
        (folder / "ranking.py").write_text(text, encoding="utf-8")
        check(f"{version}: tests", ("36 passed, 3 xfailed", []), pytest(folder))
        check(f"{version}: the same answers", same, compare(folder))
    for version in VERSIONS[5:]:
        check(f"{version}: the same answers", same, compare(folder, version[:-3]))

    broken = final.replace("return (-hit.score, hit.source)", "return -hit.score")
    check("the key can be shortened", True, broken != final)
    (folder / "ranking.py").write_text(broken, encoding="utf-8")
    check("without the name in the key: one test sees it",
          ("1 failed, 35 passed, 3 xfailed", ["test_ranking.py::test_equal_scores_are_ordered_by_name"]), pytest(folder))
    check("without the name in the key: compare.py sees it", False, compare(folder) == same)
    (folder / "ranking.py").write_text(final, encoding="utf-8")

    check("the example in the docstring", 0, run(folder, sys.executable, "-m", "doctest", "ranking.py").returncode)
    (folder / "ranking.py").write_text(final.replace("    1\n    \"\"\"", "    2\n    \"\"\""), encoding="utf-8")
    check("a wrong example is found", 1, run(folder, sys.executable, "-m", "doctest", "ranking.py").returncode)
    (folder / "ranking.py").write_text(final, encoding="utf-8")
    check("faults", "6 of 7 faults found", run(folder, sys.executable, "faults.py").stdout.splitlines()[-1])
    if importlib.util.find_spec("mypy"):
        check("types", 0, run(folder, sys.executable, "-m", "mypy", "--strict", "aimee.py").returncode)
    else:
        print("left out: mypy is missing")


def overview(folder):
    for version in ("overview.py", "small.py", "deep.py"):
        shutil.copy(HERE / "overview" / version, folder / "overview.py")
        check(version, ("5 passed", []), pytest(folder))


def languages(folder):
    for name in ("tally.go", "count.go"):
        check(name, True, run(folder, "go", "run", name).stdout.startswith("key: 2\n"))
    check("gofmt", "tally.go\n", run(folder, "gofmt", "-l", "tally.go", "count.go").stdout)
    check("go vet, messy", True, "Printf call needs 2 args but has 3 args" in run(folder, "go", "vet", "tally.go").stderr)
    check("go vet, clean", 0, run(folder, "go", "vet", "count.go").returncode)
    for name in ("tally", "count"):
        run(folder, "rustc", "--edition", "2024", f"{name}.rs")
        check(f"{name}.rs", "key: 2\n", run(folder, str(folder / name)).stdout)
    if shutil.which("clippy-driver") and shutil.which("rustfmt"):
        check("clippy, messy", True, "6 warnings emitted" in run(folder, "clippy-driver", "--edition", "2024", "tally.rs").stderr)
        check("clippy, clean", "", run(folder, "clippy-driver", "--edition", "2024", "count.rs").stderr)
        check("rustfmt, clean", 0, run(folder, "rustfmt", "--edition", "2024", "--check", "count.rs").returncode)
    else:
        print("left out: rustfmt or clippy is missing")


if importlib.util.find_spec("pytest") is None:
    print("skipped: pytest is missing")
    sys.exit(77)
for tool in ("go", "rustc"):
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    # As the reader has it: overview and languages beside the folder aimee
    beside = Path(temporary).resolve()
    shutil.copytree(HERE, beside / "aimee", ignore=shutil.ignore_patterns("overview", "languages", "test.py", "__pycache__", ".*_cache"))
    shutil.copytree(COLLECTION, beside / "aimee" / "collection")
    (beside / "overview").mkdir()
    shutil.copy(HERE / "overview" / "test_overview.py", beside / "overview")
    shutil.copytree(HERE / "languages", beside / "languages")
    aimee(beside / "aimee")
    overview(beside / "overview")
    languages(beside / "languages")
sys.exit(f"{len(failures)} failed" if failures else 0)
