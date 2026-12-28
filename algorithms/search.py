# The same two searches as in search.go and search.rs.
from measure import milliseconds


def linear(numbers, wanted):
    for place in range(len(numbers)):
        if numbers[place] == wanted:
            return place
    return None


def binary(numbers, wanted):
    low = 0
    high = len(numbers)
    while low < high:
        middle = (low + high) // 2
        if numbers[middle] < wanted:
            low = middle + 1
        else:
            high = middle
    if low < len(numbers) and numbers[low] == wanted:
        return low
    return None


if __name__ == "__main__":
    for size in (1000, 1_000_000):
        numbers = list(range(0, 2 * size, 2))
        wanted = numbers[-1]
        assert linear(numbers, wanted) == binary(numbers, wanted) == size - 1
        print(size, "linear", milliseconds(linear, numbers, wanted), "ms")
        print(size, "binary", milliseconds(binary, numbers, wanted), "ms")
