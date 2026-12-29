# Which titles are in the catalog twice? Two ways to the same answer.
from catalog import make_titles
from measure import milliseconds


def by_pairs(titles):
    twice = []
    for first in range(len(titles)):
        for second in range(first + 1, len(titles)):
            if titles[first] == titles[second]:
                twice.append(titles[first])
    return twice


def by_set(titles):
    seen = set()
    twice = []
    for title in titles:
        if title in seen:
            twice.append(title)
        seen.add(title)
    return twice


if __name__ == "__main__":
    for number in (1000, 2000, 4000):
        titles = make_titles(number)
        assert sorted(by_pairs(titles)) == sorted(by_set(titles))
        print(number, "titles:", milliseconds(by_pairs, titles), milliseconds(by_set, titles), "ms")
