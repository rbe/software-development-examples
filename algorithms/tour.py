# The shortest round trip: try every order, or always go to the nearest place.
from itertools import permutations
from math import dist, factorial
from time import perf_counter

PLACES = {
    "church": (0, 0), "bakery": (2, 1), "school": (5, 2), "library": (4, 6), "station": (9, 3),
    "town hall": (3, 3), "museum": (8, 8), "pharmacy": (1, 5), "cinema": (6, 5),
}


def length(tour):
    # From each stop to the next one, and from the last one home.
    return sum(dist(PLACES[a], PLACES[b]) for a, b in zip(tour, tour[1:] + tour[:1]))


def shortest(start):
    others = [place for place in PLACES if place != start]
    return min(([start, *order] for order in permutations(others)), key=length)


def nearest(start):
    tour = [start]
    left = set(PLACES) - {start}
    while left:
        # sorted: of two places equally near, always take the same one.
        here = PLACES[tour[-1]]
        following = min(sorted(left), key=lambda place: dist(here, PLACES[place]))
        tour.append(following)
        left.remove(following)
    return tour


if __name__ == "__main__":
    for way in (nearest, shortest):
        start = perf_counter()
        tour = way("church")
        print(f"{way.__name__}: {length(tour):.1f} in {(perf_counter() - start) * 1000:.3f} ms")
        print("  " + ", ".join(tour))
    print("orders tried:", factorial(len(PLACES) - 1))
