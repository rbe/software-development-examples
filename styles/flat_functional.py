# Program 4 of flat.py in functional style.
BILLS = (("Ada", 30), ("Ben", 12), ("Ada", 8), ("Cem", 25))


def sum_of(bills, person):
    return sum([amount for name, amount in bills if name == person])


def sums_of(bills):
    return {name: sum_of(bills, name) for name, _ in bills}


if __name__ == "__main__":
    print(sums_of(BILLS))
    assert sums_of(BILLS) == {"Ada": 38, "Ben": 12, "Cem": 25}
    assert sums_of(BILLS) == sums_of(BILLS)
    assert sums_of(()) == {}
