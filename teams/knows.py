"""Who has worked on which file? Asks the history of Git: python3 knows.py FOLDER"""
import subprocess
import sys
from collections import Counter, defaultdict


def git(folder, *words):
    return subprocess.run(["git", "-C", folder, *words], capture_output=True, encoding="utf-8", check=True).stdout


def who_changed(folder):
    people = defaultdict(Counter)
    for line in git(folder, "log", "--no-merges", "--format=@%an", "--name-only").splitlines():
        if line.startswith("@"):
            author = line[1:]
        elif line:
            people[line][author] += 1
    return people


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "."
    people = who_changed(folder)
    for name in git(folder, "ls-files").splitlines():
        shares = ", ".join(f"{who} {count}" for who, count in people[name].most_common())
        alone = "   <- one person only" if len(people[name]) == 1 else ""
        print(f"{name:<16}{shares}{alone}")


if __name__ == "__main__":
    main()
