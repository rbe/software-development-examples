"""With the folder `collection` beside the programs: `python3 -m pytest`; for the exercise: `python3 history.py`"""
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
PYTEST = (sys.executable, "-m", "pytest", "-q")
failures = []


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def run(folder, *command):
    # Settings of its own, so that the settings of this computer change nothing.
    settings = {"PYTHONUTF8": "1", "GIT_CONFIG_GLOBAL": str(CONFIG), "GIT_CONFIG_NOSYSTEM": "1"}
    return subprocess.run(command, cwd=folder, capture_output=True, encoding="utf-8", timeout=120,
                          env={**os.environ, **settings})


def git(folder, *words):
    return run(folder, "git", *words).stdout.strip()


def last_line(folder, *command):
    return run(folder, *command).stdout.splitlines()[-1].split(" in ")[0]


def replace(path, old, new):
    text = path.read_text(encoding="utf-8")
    check(f"{path.name} has {old!r}", True, old in text)
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")


def aimee(folder):
    (folder / "notes").mkdir()
    (folder / "notes" / "private.txt").write_text("private\n", encoding="utf-8")
    check("all tests", "36 passed, 3 xfailed", last_line(folder, *PYTEST))
    git(folder, "init")
    git(folder, "add", ".")
    git(folder, "commit", "-m", "Aimee at the end of part I")
    check("nothing left to commit", "", git(folder, "status", "--short"))
    git(folder.parent, "clone", "aimee", "copy")
    names = {path.name for path in (folder.parent / "copy").iterdir()}
    check("the clone has the collection, but no notes", (True, False, False),
          ("collection" in names, "notes" in names, "__pycache__" in names))
    check("the number of text.py", "8a0bda89ccaccaf14718ab9f82a7deabff14795f", git(folder, "hash-object", "text.py"))

    first = "with today's date if it has none"
    git(folder, "switch", "-c", "brackets")
    replace(folder / "aimee.py", first, "or ask for it")
    git(folder, "commit", "-a", "-m", "One text")
    git(folder, "switch", "main")
    replace(folder / "aimee.py", first, "with a date")
    git(folder, "commit", "-a", "-m", "Another text")
    check("a conflict", True, "CONFLICT (content): Merge conflict in aimee.py" in git(folder, "merge", "brackets"))
    check("the marks reach the user", True, "<<<<<<< HEAD" in run(folder, sys.executable, "aimee.py", "help").stderr)


def bisect(folder, good, test, body):
    """The first bad commit, found by a test that is in no commit yet."""
    (folder / test).write_text(body, encoding="utf-8")
    git(folder, "bisect", "start", "HEAD", good)
    found = git(folder, "bisect", "run", *PYTEST, test)
    git(folder, "bisect", "reset")
    check("back on main", "main", git(folder, "branch", "--show-current"))
    return next(line[:7] for line in found.splitlines() if line.replace("'", "").endswith(" is the first bad commit")), found.count("running ")


def raffle(folder):
    check("the last commit", "cd3fd45 README: thank the helpers", git(folder, "log", "--oneline", "-1"))
    check("green, and still faulty", "4 passed", last_line(folder, *PYTEST))
    drum = "from raffle import tickets\n\n\ndef test_all_tickets_are_in_the_drum():\n    assert len(tickets(1, 300)) == 300\n"
    check("the lost ticket", ("167d5fb", 5), bisect(folder, "b74ec47", "test_drum.py", drum))
    five = "from raffle import price\n\n\ndef test_five_tickets():\n    assert price(5) == 9\n"
    check("the price", "35cff43", bisect(folder, "810b8c4", "test_five.py", five)[0])
    replace(folder / "raffle.py", "range(first, last)", "range(first, last + 1)")
    replace(folder / "raffle.py", "    if count % 3 > 0:\n        total += SINGLE\n", "    total += count % 3 * SINGLE\n")
    check("both faults repaired", "6 passed", last_line(folder, *PYTEST))


def merges(folder):
    """The four cases of the exercise."""
    program, readme = folder / "raffle.py", folder / "README.md"
    change = "def change(paid, count):\n    return paid - count * SINGLE\n\n\ndef print_winners"
    cases = [("one", ("PRIZES = 14", "PRIZES = 15"), (readme, "Thanks to", "Thank you,"), 0),
             ("two", ("PRIZES = 15", "PRIZES = 16"), (program, "seed=2026", "seed=2027"), 0),
             ("three", ("PRIZES = 16", "PRIZES = 17"), (program, "PRIZES = 16", "PRIZES = 18"), 1),
             ("four", ("SINGLE", "ONE"), (program, "def print_winners", change), 0)]
    for name, on_branch, on_main, expected in cases:
        git(folder, "switch", "-c", name)
        replace(program, *on_branch)
        git(folder, "commit", "-a", "-m", name)
        git(folder, "switch", "main")
        replace(*on_main)
        git(folder, "commit", "-a", "-m", f"main {name}")
        check(f"case {name}", expected, run(folder, "git", "merge", "--no-edit", name).returncode)
        if expected:
            git(folder, "merge", "--abort")
    check("green", "4 passed", last_line(folder, *PYTEST))
    called = run(folder, sys.executable, "-c", "import raffle; print(raffle.change(10, 2))")
    check("and broken", True, "NameError: name 'SINGLE' is not defined" in called.stderr)


def remote(above):
    """A bare copy as the remote, a second person, a refused push and a rebase."""
    ours, theirs = above / "festival", above / "helper"
    check("festival", "festival: 24 commits\n", run(above, sys.executable, str(HERE / "history.py"), "festival").stdout)
    git(above, "clone", "--bare", "festival", "festival.git")
    git(ours, "remote", "add", "origin", "../festival.git")
    check("push -u", 0, run(ours, "git", "push", "-u", "origin", "main").returncode)
    git(above, "clone", "festival.git", "helper")
    replace(theirs / "README.md", "sold tickets.\n", "sold tickets.\nThe drum stands next to the cake.\n")
    git(theirs, "commit", "-a", "-m", "README: where the drum stands")
    check("the first push", 0, run(theirs, "git", "push").returncode)
    replace(ours / "raffle.py", "PRIZES = 14", "PRIZES = 15")
    git(ours, "commit", "-a", "-m", "One more prize")
    check("the second push is refused", True, "[rejected]" in run(ours, "git", "push").stderr)
    before = git(ours, "rev-parse", "HEAD")
    git(ours, "fetch")
    git(ours, "rebase", "origin/main")
    check("the rebase makes a new commit", True, before != git(ours, "rev-parse", "HEAD"))
    check("one straight line", ["One more prize", "README: where the drum stands", "README: thank the helpers"],
          git(ours, "log", "--format=%s", "-3").splitlines())
    check("no merge", "", git(ours, "log", "--merges", "--oneline"))
    check("now the push works", 0, run(ours, "git", "push").returncode)
    git(theirs, "pull")
    check("both have the same commit", git(ours, "rev-parse", "HEAD"), git(theirs, "rev-parse", "HEAD"))

    replace(ours / "raffle.py", "seed=2026", "seed=2027")
    git(ours, "stash")
    check("stash: clean", "", git(ours, "status", "--short"))
    git(ours, "stash", "pop")
    check("stash pop: back", "M raffle.py", git(ours, "status", "--short"))
    git(ours, "switch", "-c", "idea")
    git(ours, "commit", "-a", "-m", "Another seed")
    git(ours, "switch", "main")
    check("branch -d refuses", True, "not fully merged" in run(ours, "git", "branch", "-d", "idea").stderr)
    check("branch -D deletes", 0, run(ours, "git", "branch", "-D", "idea").returncode)


if importlib.util.find_spec("pytest") is None or not shutil.which("git"):
    print("skipped: pytest or git is missing")
    sys.exit(77)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporary:
    above = Path(temporary).resolve()
    CONFIG = above / "gitconfig"
    CONFIG.write_text("[user]\n\tname = Kim Example\n\temail = kim@example.org\n[init]\n\tdefaultBranch = main\n"
                      "[core]\n\tautocrlf = false\n", encoding="utf-8")
    shutil.copytree(HERE, above / "aimee", ignore=shutil.ignore_patterns("test.py", "__pycache__", ".pytest_cache", ".git"))
    shutil.copytree(COLLECTION, above / "aimee" / "collection")
    aimee(above / "aimee")
    for name in ("raffle", "practice-raffle"):
        check(name, f"{name}: 24 commits\n", run(above, sys.executable, str(HERE / "history.py"), name).stdout)
    raffle(above / "raffle")
    merges(above / "practice-raffle")
    remote(above)
sys.exit(f"{len(failures)} failed" if failures else 0)
