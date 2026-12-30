"""How much information is in a text? Counts characters only."""
from collections import Counter
from math import log2
from pathlib import Path


def bits_per_character(text):
    counts = Counter(text)
    bits = 0
    for count in counts.values():
        share = count / len(text)
        bits += share * log2(1 / share)
    return bits


if __name__ == "__main__":
    for name, text in [
        ("always a", "aaaaaaaa"),
        ("a or b", "abbababa"),
        ("eight different", "abcdefgh"),
        ("the log", Path("hut.txt").read_text(encoding="utf-8")),
    ]:
        print(f"{name}: {bits_per_character(text):.2f}")
