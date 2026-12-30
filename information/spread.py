"""Solution of part D: send the bits of a block far apart, so that a long disturbance hits each block once."""
from random import Random

from radio import protect_all, repair_all


def spread(bits):
    return [bits[i] for place in range(7) for i in range(place, len(bits), 7)]


def gather(bits):
    blocks = len(bits) // 7
    return [bits[place * blocks + block] for block in range(blocks) for place in range(7)]


def disturb(bits, start, length):
    """A crackle: turns over all bits from start on."""
    return bits[:start] + [1 - bit for bit in bits[start:start + length]] + bits[start + length:]


if __name__ == "__main__":
    message = [Random(5).getrandbits(1) for _ in range(400)]
    sent = protect_all(message)
    print("in order:", repair_all(disturb(sent, 200, 30)) == message)
    print("spread:  ", repair_all(gather(disturb(spread(sent), 200, 30))) == message)
