"""Notice that something has changed: three checks for the same line."""
import zlib


def parity(data):
    ones = sum(byte.bit_count() for byte in data)
    return ones % 2


sent = b"temperature -7 wind west 4"
one_wrong = b"temperature -7 wind west 5"
two_wrong = b"temperature -7 wind west 7"
swapped = b"temperature -4 wind west 7"

for data in [sent, one_wrong, two_wrong, swapped]:
    print(data.decode(), "| parity", parity(data), "| sum", sum(data) % 256, f"| CRC {zlib.crc32(data):08x}")
