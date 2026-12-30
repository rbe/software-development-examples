"""What ready-made compressors make of different data."""
import lzma
import zlib
from pathlib import Path
from random import Random

log = Path("hut.txt").read_bytes()
noise = Random(1).randbytes(len(log))

for name, data in [
    ("the log", log),
    ("random bytes", noise),
    ("zeros", bytes(len(log))),
    ("the log, twice packed", zlib.compress(log)),
]:
    small = zlib.compress(data)
    assert zlib.decompress(small) == data
    print(f"{name}: {len(data)} bytes, zlib {len(small)}, lzma {len(lzma.compress(data))}")
