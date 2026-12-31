# Is a value there? A list walks, a set goes straight to the place, a search tree goes left or right.
from random import Random
from measure import milliseconds
from search_tree import ask as ask_tree, planted


def ask(items, value):
    for _ in range(100):
        value in items


for size in (100, 10_000, 1_000_000):
    names = [f"note-{number}" for number in range(size)]
    print(size, "names, asked 100 times, in ms")
    for kind in (list, set):
        print(" ", kind.__name__, milliseconds(ask, kind(names), "note-5x"))
    Random(1).shuffle(names)
    print("  tree", milliseconds(ask_tree, planted(names), "note-5x"))
