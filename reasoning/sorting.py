# Sorting by inserting, with the sentence that is true in every round.
from collections import Counter


def in_order(values):
    return all(a <= b for a, b in zip(values, values[1:]))


def insertion_sort(values):
    done = []
    for number, value in enumerate(values):
        # In every round: done is in order and holds the first `number` values.
        assert in_order(done) and Counter(done) == Counter(values[:number])
        place = len(done)
        while place > 0 and done[place - 1] > value:
            place -= 1
        done.insert(place, value)
    assert in_order(done) and Counter(done) == Counter(values)
    return done


if __name__ == "__main__":
    print(insertion_sort([5, 2, 4, 2]))
