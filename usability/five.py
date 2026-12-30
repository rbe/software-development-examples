"""How many of the problems do five people find? It depends on the problems."""
from random import Random

EQUAL = [0.31] * 20
MIXED = [0.61] * 8 + [0.11] * 12


def expected(chances, people):
    """The share of the problems that at least one of the people runs into, on average."""
    return sum(1 - (1 - chance) ** people for chance in chances) / len(chances)


def one_group(chances, people, random):
    found = [any(random.random() < chance for _ in range(people)) for chance in chances]
    return sum(found) / len(chances)


if __name__ == "__main__":
    for people in (1, 3, 5, 10, 15):
        print(f"{people:2} people: equal {expected(EQUAL, people):.0%}, mixed {expected(MIXED, people):.0%}")
    random = Random(8)
    groups = [one_group(MIXED, 5, random) for _ in range(1000)]
    print(f"1000 groups of five, mixed: from {min(groups):.0%} to {max(groups):.0%}")
