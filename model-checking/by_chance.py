# The same exchange as a test by chance: the line is quick, and people write slowly.
import random

from exchange import START, nothing_lost, steps

chance = random.Random(2026)


def on_a_good_line(state):
    """The steps of the exchange, but each message arrives once and is gone."""
    for name, (written, outbox, workshop, line) in steps(state):
        if name.startswith("workshop receives"):
            line = line - {("note", workshop)}
        if name.startswith("train receives"):
            line = line - {("receipt", 0)}
        yield name, (written, outbox, workshop, line)


def one_run():
    state = START
    for _ in range(20):
        possible = [step for step in on_a_good_line(state) if step[1] != state]
        writing = [after for name, after in possible if "writes" in name]
        others = [after for name, after in possible if "writes" not in name]
        if writing and (not others or chance.random() < 1 / 5000):
            state = writing[0]
        elif others:
            state = chance.choice(others)
        if not nothing_lost(state):
            return False
    return True


green = 0
while one_run():
    green += 1
print(green, "good runs, and then a lost text")
