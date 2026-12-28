# Is a value there? A list walks, a map and a set go straight to the place.
from measure import milliseconds


def ask(items, value):
    for _ in range(100):
        value in items


for size in (100, 10_000, 1_000_000):
    names = [f"note-{number}" for number in range(size)]
    print(size, "names, asked 100 times, in ms")
    for kind in (list, set):
        print(" ", kind.__name__, milliseconds(ask, kind(names), "note-x"))
