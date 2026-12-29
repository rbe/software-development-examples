# The same answer as regulars.py, with one walk through the visits.
from measure import milliseconds
from regulars import make_visits, regulars


def regulars_fast(visits):
    counts = {}
    for name in visits:
        counts[name] = counts.get(name, 0) + 1
    return [name for name in counts if counts[name] >= 3]


if __name__ == "__main__":
    for number in (1000, 2000, 4000):
        visits = make_visits(number)
        assert regulars(visits) == regulars_fast(visits)
        print(number, "visits:", milliseconds(regulars, visits), milliseconds(regulars_fast, visits), "ms")
