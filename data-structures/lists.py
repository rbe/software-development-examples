# What do the operations of a list cost? Compare a small list with a large one.
from collections import deque
from measure import milliseconds


def read_middle(items):
    for _ in range(1000):
        items[len(items) // 2]


def at_the_end(items):
    for _ in range(1000):
        items.append(0)
        items.pop()


def at_the_front(items):
    for _ in range(1000):
        items.insert(0, 0)
        items.pop(0)


def deque_front(items):
    for _ in range(1000):
        items.appendleft(0)
        items.popleft()


for size in (1000, 100_000):
    numbers = list(range(size))
    print(size, "values, 1000 times each, in ms")
    for function in (read_middle, at_the_end, at_the_front):
        print(" ", function.__name__, milliseconds(function, numbers))
    print(" ", deque_front.__name__, milliseconds(deque_front, deque(numbers)))
