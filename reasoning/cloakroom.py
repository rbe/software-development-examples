# Is coat number `wanted` still hanging? The numbers are in order.
def find(tags, wanted):
    low = 0
    high = len(tags) - 1
    while low < high:
        middle = (low + high) // 2
        if tags[middle] == wanted:
            return middle
        if tags[middle] < wanted:
            low = middle + 1
        else:
            high = middle - 1
    return None


if __name__ == "__main__":
    tags = [203, 207, 208, 211, 212, 214, 219, 220, 226, 231]
    for wanted in (212, 207, 220, 230):
        print(wanted, find(tags, wanted))
