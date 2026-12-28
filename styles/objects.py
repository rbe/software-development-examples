# The small search, object-oriented: entries that answer for themselves.
import sys
from pathlib import Path

from notes import read_folder
from text import split


class Entry:
    def __init__(self, name, text):
        self.name = name
        self._words = split(text)

    def count(self, wanted):
        total = 0
        for word in wanted:
            if word not in self._words:
                return 0
            total += self._words.count(word)
        return total


class Document(Entry):
    def count(self, wanted):
        # A long lease contains nearly every word many times, so once is enough.
        return min(super().count(wanted), 1)


class Archive:
    def __init__(self):
        self._entries = []

    def add(self, entry):
        self._entries.append(entry)

    def search(self, wanted):
        hits = []
        for entry in self._entries:
            count = entry.count(wanted)
            if count > 0:
                hits.append((-count, entry.name))
        return sorted(hits)


def main():
    archive = Archive()
    notes, _ = read_folder(Path("collection"))
    for name, text in notes.items():
        archive.add(Entry(name, text))
    for count, name in archive.search(split(" ".join(sys.argv[1:]))):
        print(-count, name)


if __name__ == "__main__":
    main()
