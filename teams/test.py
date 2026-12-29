"""`python3 history.py`, which makes the folder `rounds`; `python3 knows.py rounds`; `python3 agreed.py rounds/stops.py`; `rustc --edition 2024 deprecated.rs` and then `./deprecated`"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PYTEST = (sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider")
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command):
    # Settings of its own, so that the settings of this computer change nothing.
    person = {f"GIT_{role}_{key}": value for role in ("AUTHOR", "COMMITTER")
              for key, value in (("NAME", "Marit"), ("EMAIL", "marit@example.org"))}
    settings = {"PYTHONUTF8": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", **person}
    return subprocess.run(command, cwd=folder, capture_output=True, encoding="utf-8", timeout=120, env={**os.environ, **settings})


def last_line(folder, *options):
    return run(folder, *PYTEST, *options).stdout.splitlines()[-1].split(" in ")[0]


def git(folder, *words):
    return run(folder, "git", *words).stdout.strip()


def team(folder):
    check("history.py", "rounds: 14 commits on main, and the branches meters and minutes\n", run(folder, sys.executable, "history.py").stdout)
    rounds = folder / "rounds"
    check("the same commits for everybody", "ab1d7f4", git(rounds, "rev-parse", "--short=7", "main"))
    check("knows.py", ["rounds.py       Joon 2, Adaeze 1, Marit 1", "send.py         Levin 4   <- one person only",
                       "stops.py        Adaeze 1, Marit 1", "test_rounds.py  Joon 2, Marit 1, Adaeze 1"],
          run(folder, sys.executable, "knows.py", "rounds").stdout.splitlines())
    check("main", "4 passed", last_line(rounds))
    for branch, result in (("meters", "4 passed"), ("minutes", "5 passed")):
        git(rounds, "switch", branch)
        check(f"branch {branch}", result, last_line(rounds))
    git(rounds, "switch", "main")
    git(rounds, "merge", "minutes")
    merged = git(rounds, "merge", "--no-edit", "meters")
    check("no conflict", (True, False), ("Merge made" in merged, "CONFLICT" in merged))
    check("and a red test", "1 failed, 4 passed", last_line(rounds))
    check("eight days", True, "assert 12010 == 22" in run(rounds, *PYTEST).stdout)
    git(rounds, "reset", "--hard", "ORIG_HEAD")
    shutil.copy(folder / "expand" / "stops.py", rounds / "stops.py")
    check("old and new side by side", "5 passed, 17 warnings", last_line(rounds))
    check("who still uses the old one", "5 failed", last_line(rounds, "-W", "error::DeprecationWarning"))


def agreement(folder):
    def agreed(source):
        (folder / "sample.py").write_text(source, encoding="utf-8")
        result = run(folder, sys.executable, "agreed.py", "sample.py")
        return result.returncode, result.stdout.strip()

    result = run(folder / "rounds", sys.executable, "../agreed.py", "rounds.py", "send.py", "stops.py")
    check("find_stop breaks the agreement", (1, True),
          (result.returncode, "find_stop can return None, so call it maybe_find_stop" in result.stdout))
    check("the right name", (0, ""), agreed("def maybe_find(a):\n    if a:\n        return a\n    return None\n"))
    check("a needless maybe", (1, "sample.py:1: maybe_one never returns None, so drop the maybe_"), agreed("def maybe_one():\n    return 1\n"))
    check("only does something", (0, ""), agreed("def say(a):\n    if not a:\n        return\n    print(a)\n"))
    check("the gap: no return at the end", (0, ""), agreed("def first(a):\n    for b in a:\n        return b\n"))


def pause(folder):
    # Part A of the exercise: the test must notice the two seconds.
    rounds = folder / "rounds"
    (rounds / "test_send.py").write_text(
        "from send import pause\n\n\ndef test_first_pause_is_longer_than_five_seconds():\n    assert pause(1) > 5\n", encoding="utf-8")
    check("seven seconds", "1 passed", last_line(rounds, "test_send.py"))
    send = rounds / "send.py"
    send.write_text(send.read_text(encoding="utf-8").replace("return 7 *", "return 2 *"), encoding="utf-8")
    check("two seconds", "1 failed", last_line(rounds, "test_send.py"))


def rust(folder):
    result = run(folder, "rustc", "--edition", "2024", "deprecated.rs")
    check("Rust warns", True, "use of deprecated function `distance`: use distance_in_meters" in result.stderr)
    check("and it still works", "0.5 km\n", run(folder, str(folder / ("deprecated.exe" if os.name == "nt" else "deprecated"))).stdout)


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as place:
    folder = Path(place) / "teams"
    shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns("rounds", "__pycache__"))
    team(folder)
    agreement(folder)
    pause(folder)
    rust(folder)
sys.exit(1 if failures else 0)
