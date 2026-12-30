# How the number of states grows with the number of texts, and with a second train.
from time import perf_counter

import numbered
from checker import check


def steps(state):
    return numbered.steps(state, keep_newer=True)


def two_trains(states):
    first, second = states
    for name, after in steps(first):
        yield name, (after, second)
    for name, after in steps(second):
        yield name, (first, after)


START = (0, False, 0, frozenset())
for texts in range(1, 7):
    numbered.TEXTS = texts
    began = perf_counter()
    one, _ = check(START, steps, lambda state: True)
    print(f"{texts} texts: {one:6} states", end="")
    if texts <= 3:
        two, _ = check((START, START), two_trains, lambda state: True)
        print(f", with two trains {two:8}", end="")
    print()
