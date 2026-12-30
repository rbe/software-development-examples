# The same search, and a program that watches every sentence of the proof.
from itertools import combinations_with_replacement


def smaller(numbers, wanted):
    return all(number < wanted for number in numbers)


def not_smaller(numbers, wanted):
    return all(number >= wanted for number in numbers)


def first_not_smaller(numbers, wanted):
    assert numbers == sorted(numbers), "before: in order"
    low = 0
    high = len(numbers)
    while low < high:
        assert smaller(numbers[:low], wanted), "left of low"
        assert not_smaller(numbers[high:], wanted), "from high on"
        width = high - low
        middle = (low + high) // 2
        if numbers[middle] < wanted:
            low = middle + 1
        else:
            high = middle
        assert 0 <= high - low < width, "the gap must shrink"
    assert smaller(numbers[:low], wanted), "after: left"
    assert not_smaller(numbers[low:], wanted), "after: right"
    return low


def all_small_lists(longest, values):
    for length in range(longest + 1):
        yield from combinations_with_replacement(range(values), length)


if __name__ == "__main__":
    calls = 0
    for numbers in all_small_lists(longest=7, values=6):
        for wanted in range(-1, 7):
            first_not_smaller(list(numbers), wanted)
            calls += 1
    print(calls, "calls, every sentence was true")
