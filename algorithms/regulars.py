# Who has come to at least three concerts? Correct, and slow.
from random import Random


def make_visits(number):
    # One name per visit, in the order of the visits.
    chance = Random(1)
    return [f"Guest {chance.randrange(number)}" for _ in range(number)]


def regulars(visits):
    names = []
    for name in visits:
        if visits.count(name) >= 3 and name not in names:
            names.append(name)
    return names
