# The small search, functional: values go in, new values come out.
import sys
from pathlib import Path

from notes import read_folder
from text import split


def count_wanted(found, wanted):
    counts = [found.count(word) for word in wanted]
    if 0 in counts:
        return 0
    return sum(counts)


def search(notes, wanted, count=count_wanted):
    counted = map(lambda name: (-count(split(notes[name]), wanted), name), notes)
    hits = filter(lambda hit: hit[0] < 0, counted)
    return sorted(hits)


def main():
    notes, _ = read_folder(Path("collection"))
    for count, name in search(notes, split(" ".join(sys.argv[1:]))):
        print(-count, name)


if __name__ == "__main__":
    main()
