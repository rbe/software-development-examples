# The small search, procedural: the steps have names.
import sys
from pathlib import Path

from notes import read_folder
from text import split


def count_wanted(found, wanted):
    count = 0
    for word in wanted:
        if word not in found:
            return 0
        count += found.count(word)
    return count


def search(notes, wanted):
    hits = []
    for name, text in notes.items():
        count = count_wanted(split(text), wanted)
        if count > 0:
            hits.append((-count, name))
    hits.sort()
    return hits


def show(hits):
    for count, name in hits:
        print(-count, name)


def main():
    notes, _ = read_folder(Path("collection"))
    show(search(notes, split(" ".join(sys.argv[1:]))))


if __name__ == "__main__":
    main()
