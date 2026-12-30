# A model checker: visit every state that the steps can reach.
from collections import deque


def check(start, steps, always, at_the_end=lambda state: True):
    """Return the number of states and the shortest way to a bad one, or None."""
    came_from = {start: None}
    waiting = deque([start])
    while waiting:
        state = waiting.popleft()
        possible = [(name, after) for name, after in steps(state) if after != state]
        if not always(state) or not possible and not at_the_end(state):
            return len(came_from), way_to(state, came_from)
        for name, after in possible:
            if after not in came_from:
                came_from[after] = (name, state)
                waiting.append(after)
    return len(came_from), None


def way_to(state, came_from):
    way = []
    while came_from[state]:
        name, state = came_from[state]
        way.append(name)
    return way[::-1]


def report(title, *question):
    count, way = check(*question)
    print(f"{title}: {count} states,", "nothing bad" if way is None else "a bad one:")
    for number, name in enumerate(way or [], 1):
        print(f"  {number}. {name}")
