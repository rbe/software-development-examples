# The search of chapter "Algorithms", with its reasons written beside it.
def first_not_smaller(numbers, wanted):
    """Before: numbers is in order.
    After: everything before the result is smaller than wanted,
    and everything from the result on is not smaller."""
    low = 0
    high = len(numbers)
    # In every round: all before low are smaller, all from high on are not.
    while low < high:
        middle = (low + high) // 2
        if numbers[middle] < wanted:
            low = middle + 1
        else:
            high = middle
    return low


def find(numbers, wanted):
    place = first_not_smaller(numbers, wanted)
    if place < len(numbers) and numbers[place] == wanted:
        return place
    return None
