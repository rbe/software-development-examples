"""Builds the folder `rounds`: the program of an invented kitchen, 14 commits by four people, and two open branches.

Names, e-mail addresses and dates are fixed, so that every reader gets the same commit ids."""
import os
import subprocess
import sys
from pathlib import Path

LAST_PART = '''

def find_stop(stops, name):
    for stop in stops:
        if stop.name == name:
            return stop
    return None
'''
KILOMETERS = '''def distance(a, b):
    # In kilometers. The bike follows the streets, so there is no shortcut.
    return (abs(a.east - b.east) + abs(a.north - b.north)) / 1000
'''
METERS = '''def distance(a, b):
    # In meters. The bike follows the streets, so there is no shortcut.
    return abs(a.east - b.east) + abs(a.north - b.north)
'''
STOP = '''from dataclasses import dataclass


@dataclass
class Stop:
    name: str
    east: int  # meters from the kitchen
    north: int


''' + KILOMETERS
PLAN = '''from stops import Stop, distance

KITCHEN = Stop("Kitchen", 0, 0)


def plan(stops):
    # From each stop to the nearest one that is left.
    order = [KITCHEN]
    while stops:
        nearest = min(stops, key=lambda stop: distance(order[-1], stop))
        stops.remove(nearest)
        order.append(nearest)
    return order
'''
LENGTH = '''

def length(order):
    return sum(distance(a, b) for a, b in zip(order, order[1:]))
'''
TESTS = '''from rounds import KITCHEN, length, plan
from stops import Stop

GARDEN = Stop("Garden", 500, 0)
TOWER = Stop("Tower", 1000, 500)


def test_nearest_stop_first():
    assert plan([TOWER, GARDEN])[1:3] == [GARDEN, TOWER]
'''
SEND = '''def text_for(order):
    return " > ".join(stop.name for stop in order)
'''
PAUSE = '''

def pause(attempt):
    return 2 * attempt
'''

# Person, day, message, file, old text, new text. Without an old text, the new one goes to the end.
MAIN = [
    ("Marit", "02-03", "Say what a stop is", "stops.py", "", STOP),
    ("Marit", "02-05", "Plan the round", "rounds.py", "", PLAN),
    ("Joon", "02-10", "Test the order", "test_rounds.py", "", TESTS),
    ("Levin", "02-12", "Write the message for the driver", "send.py", "", SEND),
    ("Joon", "02-19", "Go back to the kitchen at the end", "rounds.py", "return order\n", "return order + [KITCHEN]\n"),
    ("Joon", "02-19", "Test the way back", "test_rounds.py", "",
     "\n\ndef test_round_ends_at_the_kitchen():\n    assert plan([GARDEN])[-1] == KITCHEN\n"),
    ("Levin", "02-26", "Wait before sending again", "send.py", "", PAUSE),
    ("Adaeze", "03-04", "Add up the length", "rounds.py", "", LENGTH),
    ("Adaeze", "03-04", "Test the length", "test_rounds.py", "",
     "\n\ndef test_length():\n    assert length(plan([TOWER, GARDEN])) == 3\n"),
    ("Joon", "03-11", "Leave the list of the caller alone", "rounds.py", "    order = [KITCHEN]\n    while stops:\n",
     "    stops = list(stops)\n    order = [KITCHEN]\n    while stops:\n"),
    ("Adaeze", "03-18", "Find a stop by its name", "stops.py", "", LAST_PART),
    ("Levin", "04-01", "Quick fix", "send.py", "return 2 * attempt", "return 7 * attempt"),
    ("Levin", "04-02", "Really fix it", "send.py", "    return 7", "    # Do not change!\n    return 7"),
    ("Marit", "04-15", "Test an empty round", "test_rounds.py", "",
     "\n\ndef test_empty_round():\n    assert length(plan([])) == 0\n"),
]
BRANCHES = {
    "meters": [
        ("Marit", "06-02", "Give distances in meters", "stops.py", KILOMETERS, METERS),
        ("Marit", "06-02", "Test the length in meters", "test_rounds.py", "== 3\n", "== 3000\n"),
    ],
    "minutes": [
        ("Joon", "06-03", "Say how long a round takes", "times.py", "", '''from rounds import length


def minutes(order):
    # The cargo bike needs 4 minutes for a kilometer, and each stop takes 5.
    stops = len(order) - 2
    return length(order) * 4 + stops * 5
'''),
        ("Joon", "06-03", "Test the minutes", "test_times.py", "", '''from rounds import plan
from stops import Stop
from times import minutes


def test_minutes():
    assert minutes(plan([Stop("Garden", 500, 0), Stop("Tower", 1000, 500)])) == 22
'''),
    ],
}


def git(folder, *words, who="Marit", day="02-01"):
    person = {"NAME": who, "EMAIL": f"{who.lower()}@example.org", "DATE": f"2026-{day}T18:00:00+0000"}
    fixed = {f"GIT_{role}_{key}": value for role in ("AUTHOR", "COMMITTER") for key, value in person.items()}
    settings = ["-c", "commit.gpgsign=false", "-c", "core.autocrlf=false"]
    subprocess.run(["git", *settings, *words], cwd=folder, env={**os.environ, **fixed}, check=True)


def commit(folder, changes):
    for who, day, message, name, old, new in changes:
        path = folder / name
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if old not in text:
            sys.exit(f"{message}: the old text is not in {name}")
        path.write_text(text.replace(old, new) if old else text + new, encoding="utf-8", newline="\n")
        git(folder, "add", name)
        git(folder, "commit", "--quiet", "-m", message, who=who, day=day)


def main():
    folder = Path("rounds")
    if folder.exists():
        sys.exit("The folder rounds exists already. Delete it first.")
    folder.mkdir()
    git(folder, "init", "--quiet", "--initial-branch=main", "--object-format=sha1")
    # Python's own files stay out, and that is no change by anybody in the team.
    (folder / ".git" / "info" / "exclude").write_text("__pycache__/\n.pytest_cache/\n", encoding="utf-8")
    commit(folder, MAIN)
    for branch, changes in BRANCHES.items():
        git(folder, "switch", "--quiet", "-c", branch, "main")
        commit(folder, changes)
    git(folder, "switch", "--quiet", "main")
    print(f"rounds: {len(MAIN)} commits on main, and the branches {' and '.join(BRANCHES)}")


if __name__ == "__main__":
    main()
