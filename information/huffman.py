"""Huffman coding: short codes for frequent characters."""
import heapq
from collections import Counter
from pathlib import Path


def make_codes(text):
    groups = [(count, char, {char: ""}) for char, count in Counter(text).items()]
    heapq.heapify(groups)
    while len(groups) > 1:
        count1, name, group1 = heapq.heappop(groups)
        count2, _, group2 = heapq.heappop(groups)
        joined = {char: "0" + code for char, code in group1.items()}
        joined |= {char: "1" + code for char, code in group2.items()}
        heapq.heappush(groups, (count1 + count2, name, joined))
    return groups[0][2]


def encode(text, codes):
    return "".join(codes[char] for char in text)


def decode(bits, codes):
    characters = {code: char for char, code in codes.items()}
    text = ""
    code = ""
    for bit in bits:
        code += bit
        if code in characters:
            text += characters[code]
            code = ""
    return text


if __name__ == "__main__":
    codes = make_codes("banana bread")
    for char in sorted(codes, key=lambda char: (len(codes[char]), codes[char])):
        print(repr(char), codes[char])
    bits = encode("banana bread", codes)
    print(bits, len(bits))
    print(decode(bits, codes))

    log = Path("hut.txt").read_text(encoding="utf-8")
    bits = encode(log, make_codes(log))
    print(f"the log: {len(log)} bytes, {len(bits) // 8} after coding, {len(bits) / len(log):.2f} bits each")
