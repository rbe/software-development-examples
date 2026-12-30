"""Send the log over a bad line in three ways."""
import zlib
from pathlib import Path
from random import Random

from hamming import protect, repair


def to_bits(data):
    return [byte >> place & 1 for byte in data for place in range(7, -1, -1)]


def to_bytes(bits):
    return bytes(int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8))


def line(bits, chance, seed):
    """Turns each bit over with this chance."""
    random = Random(seed)
    return [bit ^ (random.random() < chance) for bit in bits]


def protect_all(bits):
    return [bit for i in range(0, len(bits), 4) for bit in protect(bits[i:i + 4])]


def repair_all(bits):
    return [bit for i in range(0, len(bits), 7) for bit in repair(bits[i:i + 7])]


def unpack(data):
    try:
        return zlib.decompress(data)
    except zlib.error as error:
        return str(error)


if __name__ == "__main__":
    log = Path("hut.txt").read_bytes()
    small = zlib.compress(log)
    chance = 1 / 2000

    plain = to_bytes(line(to_bits(log), chance, seed=3))
    wrong = sum(a != b for a, b in zip(log, plain))
    print(f"plain: {len(log)} bytes sent, {wrong} characters wrong")

    packed = to_bytes(line(to_bits(small), chance, seed=3))
    print(f"packed: {len(small)} bytes sent, {unpack(packed)}")

    protected = protect_all(to_bits(small))
    received = to_bytes(repair_all(line(protected, chance, seed=3)))
    print(f"packed and protected: {len(protected) // 8} bytes sent, all right: {unpack(received) == log}")
