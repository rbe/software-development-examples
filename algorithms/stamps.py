# The fewest stamps for a letter: greedy, by trying everything, and with a memory.
STAMPS = [50, 40, 10]


def greedy(amount):
    used = []
    for stamp in STAMPS:
        while stamp <= amount:
            used.append(stamp)
            amount -= stamp
    return used


calls = 0


def fewest(amount):
    global calls
    calls += 1
    if amount == 0:
        return 0
    return 1 + min(fewest(amount - stamp) for stamp in STAMPS if stamp <= amount)


def fewest_known(amount, known):
    if amount == 0:
        return 0
    if amount not in known:
        rests = [amount - stamp for stamp in STAMPS if stamp <= amount]
        known[amount] = 1 + min(fewest_known(rest, known) for rest in rests)
    return known[amount]


if __name__ == "__main__":
    print("greedy:", greedy(80))
    for amount in (80, 160, 240, 320):
        calls = 0
        known = {}
        assert fewest(amount) == fewest_known(amount, known)
        print(f"{amount}: {known[amount]} stamps, {calls} calls, {len(known)} amounts remembered")
