"""With the folder `collection` beside the programs: `python3 -m pytest` and `python3 faults.py`; in the folder `toys`: `python3 -m pytest`, `go test fee.go fee_test.go`, or `rustc --edition 2024 --test fee.rs` and then `./fee`"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The invented notes: beside this folder in the examples repository, three levels up in the book.
COLLECTION = next(HERE / up / "collection" for up in ("..", "../../..") if (HERE / up / "collection").is_dir())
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


def with_fault(folder, file, old, new, *words):
    """What pytest says while one text in one file is replaced."""
    path = folder / file
    source = path.read_text(encoding="utf-8")
    check(f"{file} has {old!r} once", 1, source.count(old))
    path.write_text(source.replace(old, new), encoding="utf-8")
    result = pytest(folder, *words)
    path.write_text(source, encoding="utf-8")
    return result


def toys(folder):
    check("the tests of the AI are green", ("4 passed", []), pytest(folder, "test_fee_ai.py"))
    check("our tests are green", ("6 passed", []), pytest(folder, "test_fee.py"))
    check("our tests find the fault of the AI", ("3 failed, 3 passed", [f"test_fee.py::test_late_fee[{case}]" for case in ("14-0", "15-50", "23-450")]),
          with_fault(folder, "test_fee.py", "from fee import", "from fee_ai import", "test_fee.py"))

    watch = ("-m", "trace", "--count", "--missing", "--module", "pytest", "-q")
    for tests, cover, first in (("test_fee_ai.py", "cover", "    1: "), ("test_less.py", "less", ">>>>>> ")):
        if tests == "test_less.py":
            text = (folder / "test_fee_ai.py").read_text(encoding="utf-8")
            (folder / tests).write_text(text.replace("def test_on_time():\n    assert late_fee(3) == 0\n", ""), encoding="utf-8")
        run(folder, sys.executable, *watch[:4], "--coverdir", cover, *watch[4:], tests)
        lines = (folder / cover / "fee_ai.cover").read_text(encoding="utf-8").splitlines()
        check(f"coverage with {tests}", [first + "        return 0"], [line for line in lines if line.endswith("return 0")])

    program = str(folder / ("fee.exe" if os.name == "nt" else "fee"))
    check("Go: green", 0, run(folder, "go", "test", "fee.go", "fee_test.go").returncode)
    run(folder, "rustc", "--edition", "2024", "--test", "fee.rs")
    check("Rust: green", 0, run(folder, program).returncode)
    for name, old, new in (("fee.go", "days-14", "days-13"), ("fee.rs", "days - 14", "days - 13")):
        path = folder / name
        path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    found = run(folder, "go", "test", "fee.go", "fee_test.go").stdout
    check("Go: red", ["lateFee(15) = 100, expected 50", "lateFee(23) = 500, expected 450"], re.findall(r"lateFee\(.*", found))
    run(folder, "rustc", "--edition", "2024", "--test", "fee.rs")
    check("Rust: red", True, "after 15 days" in run(folder, program).stdout)


def aimee(folder):
    check("all tests", ("33 passed, 3 xfailed", []), pytest(folder))
    check("without casefold", ("9 failed, 24 passed, 3 xfailed", 9),
          (lambda line, names: (line, len(names)))(*with_fault(folder, "text.py", ".casefold()", "")))
    turned = ("ranking.py", "-hit.score", "hit.score")
    check("worst hit first: the questions stay green", ("18 passed, 3 xfailed", []), with_fault(folder, *turned, "test_questions.py"))
    check("worst hit first: one unit test sees it", ["test_ranking.py::test_best_hit_comes_first"], with_fault(folder, *turned)[1])
    check("nothing saved: only the real file shows it", ("1 failed, 2 passed", ["test_add.py::test_add_writes_the_note"]),
          with_fault(folder, "notes.py", "os.replace(temporary, path)", "pass", "test_add.py"))
    check("a question that works now", ("1 failed, 17 passed, 3 xfailed", ["test_questions.py::test_question[bin day]"]),
          with_fault(folder, "test_questions.py", '["terrace river"', '["bin day", "terrace river"', "test_questions.py"))

    hollow = folder / "test_hollow.py"
    text = "from test_ranking import INDEX, NOTES, rank\n\n\ndef test_hits_contain_the_word():\n"
    loop = '    for hit in hits:\n        assert "cellar" in NOTES[hit.source]\n'
    hits = '    hits = rank(NOTES, INDEX, ["celler"])\n'
    hollow.write_text(text + hits + loop, encoding="utf-8")
    check("a loop over nothing is green", "1 passed", pytest(folder, "test_hollow.py")[0])
    hollow.write_text(text + hits + "    assert len(hits) == 2\n" + loop, encoding="utf-8")
    check("with the number of hits, it is red", "1 failed", pytest(folder, "test_hollow.py")[0])
    hollow.unlink()

    def survivors():
        lines = run(folder, sys.executable, "faults.py").stdout.splitlines()
        return lines[-1], [line.split()[1] for line in lines if line.startswith("SURVIVED")]

    check("faults", ("4 of 7 faults found", ["ranking.py:", "notes.py:", "aimee.py:"]), survivors())
    shutil.copy(folder / "more_tests.py", folder / "test_more.py")
    check("the solution is green", ("2 passed", []), pytest(folder, "test_more.py"))
    check("faults, with the solution", ("6 of 7 faults found", ["ranking.py:"]), survivors())


if importlib.util.find_spec("pytest") is None:
    print("skipped: pytest is missing")
    sys.exit(77)
for tool in ("go", "rustc"):
    if not shutil.which(tool):
        print("skipped:", tool, "is missing")
        sys.exit(77)
with tempfile.TemporaryDirectory() as temporary:
    # As the reader has it: the folder toys beside the folder aimee
    beside = Path(temporary).resolve()
    shutil.copytree(HERE, beside / "aimee", ignore=shutil.ignore_patterns("toys", "test.py", "__pycache__", ".pytest_cache"))
    shutil.copytree(HERE / "toys", beside / "toys", ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    shutil.copytree(COLLECTION, beside / "aimee" / "collection")
    toys(beside / "toys")
    aimee(beside / "aimee")
sys.exit(f"{len(failures)} failed" if failures else 0)
