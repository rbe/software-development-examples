"""A small file can hold a very large one: unpack only up to a limit."""
import zlib


def unpack_at_most(data, limit):
    unpacker = zlib.decompressobj()
    result = unpacker.decompress(data, limit)
    if unpacker.unconsumed_tail:
        raise ValueError(f"more than {limit} bytes")
    return result


if __name__ == "__main__":
    small = zlib.compress(b"a note")
    print(unpack_at_most(small, 1_000_000))

    bomb = zlib.compress(bytes(100_000_000))
    print(len(bomb), "bytes that want to become 100000000")
    try:
        unpack_at_most(bomb, 1_000_000)
    except ValueError as error:
        print("refused:", error)
