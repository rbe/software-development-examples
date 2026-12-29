# Builds a small repository with a history: 24 commits of a raffle program.
# Name, e-mail and date are fixed, so that every reader gets the same commit ids.
import os
import subprocess
import sys
from pathlib import Path

LOOP = """    numbers = []
    number = first
    while number <= last:
        numbers.append(number)
        number += 1
    return numbers
"""
MAIN = """

if __name__ == "__main__":
    print_winners(draw(tickets(1, 300), PRIZES, seed=2026))
"""

# Message, file, old text, new text. Without an old text, the new one goes to the end.
CHANGES = [
    ("Ignore what Python makes", ".gitignore", "", "__pycache__/\n"),
    ("Number the tickets", "raffle.py", "", "import random\n\n\ndef tickets(first, last):\n" + LOOP),
    ("Test the first ticket", "test_raffle.py", "",
     "from raffle import *\n\n\ndef test_first_ticket():\n    assert tickets(1, 300)[0] == 1\n"),
    ("Draw the winners", "raffle.py", "",
     "\n\ndef draw(sold, prizes, seed):\n    return random.Random(seed).sample(sold, prizes)\n"),
    ("Test that no ticket wins twice", "test_raffle.py", "",
     "\n\ndef test_no_ticket_wins_twice():\n    assert len(set(draw(tickets(1, 300), 20, seed=1))) == 20\n"),
    ("Add a README", "README.md", "", "# Raffle of the summer festival\n\nEvery ticket has a number, from 1 on.\n"),
    ("Two euros for a ticket", "raffle.py", "", "\n\ndef price(count):\n    return count * 2\n"),
    ("Three tickets for five euros", "raffle.py", "return count * 2", "return count // 3 * 5 + count % 3 * 2"),
    ("Test the price of three tickets", "test_raffle.py", "", "\n\ndef test_price():\n    assert price(3) == 5\n"),
    ("Print the numbers with four digits", "raffle.py", "", "\n\ndef label(number):\n    return f\"{number:04d}\"\n"),
    ("Test the four digits", "test_raffle.py", "", "\n\ndef test_label():\n    assert label(7) == \"0007\"\n"),
    ("Ten prizes", "raffle.py", "import random\n", "import random\n\nPRIZES = 10\n"),
    ("README: the draw is at eight", "README.md", "", "The draw is at eight in the evening.\n"),
    ("Twelve prizes, thanks to the bakery", "raffle.py", "PRIZES = 10", "PRIZES = 12"),
    ("Print the winners", "raffle.py", "",
     "\n\ndef print_winners(winners):\n    for number in winners:\n        print(label(number))\n"),
    ("Shorten tickets()", "raffle.py", LOOP, "    return list(range(first, last))\n"),
    ("Give the prices a name", "raffle.py", "PRIZES = 12\n", "PRIZES = 12\nSINGLE = 2\nTHREE = 5\n"),
    ("Use the names of the prices", "raffle.py", "    return count // 3 * 5 + count % 3 * 2\n",
     "    total = count // 3 * THREE\n    if count % 3 > 0:\n        total += SINGLE\n    return total\n"),
    ("Print the winners in order", "raffle.py", "in winners:", "in sorted(winners):"),
    ("README: prizes that nobody collects", "README.md", "", "Prizes that nobody collects go to the kindergarten.\n"),
    ("Start the draw from the command line", "raffle.py", "", MAIN),
    ("Fourteen prizes, thanks to the bicycle shop", "raffle.py", "PRIZES = 12", "PRIZES = 14"),
    ("README: name the command", "README.md", "", "Start the draw with `python3 raffle.py`.\n"),
    ("README: thank the helpers", "README.md", "", "Thanks to everybody who sold tickets.\n"),
]


def git(folder, *words, day=1):
    who = {"NAME": "Oskar", "EMAIL": "oskar@example.org", "DATE": f"2026-06-{day:02d}T18:00:00+0000"}
    fixed = {f"GIT_{role}_{key}": value for role in ("AUTHOR", "COMMITTER") for key, value in who.items()}
    settings = ["-c", "commit.gpgsign=false", "-c", "core.autocrlf=false"]
    subprocess.run(["git", *settings, *words], cwd=folder, env={**os.environ, **fixed}, check=True)


def main():
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "raffle")
    if folder.exists():
        sys.exit(f"{folder} exists already. Name another folder, or delete that one.")
    folder.mkdir()
    git(folder, "init", "--quiet", "--initial-branch=main", "--object-format=sha1")
    for day, (message, name, old, new) in enumerate(CHANGES, start=1):
        path = folder / name
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if old == "":
            text += new
        else:
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8", newline="\n")
        git(folder, "add", name)
        git(folder, "commit", "--quiet", "-m", message, day=day)
    print(f"{folder}: {len(CHANGES)} commits")


if __name__ == "__main__":
    main()
