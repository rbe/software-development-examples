"""Say it once: replace what was there before by a pointer to it (after Ziv and Lempel, 1977)."""
from pathlib import Path


def longest(text, here):
    best = (0, 0)
    for start in range(max(0, here - 1000), here):
        length = 0
        while here + length < len(text) and text[start + length] == text[here + length]:
            length += 1
        if length >= best[1]:
            best = (here - start, length)
    return best


def pack(text):
    parts = []
    here = 0
    while here < len(text):
        back, length = longest(text, here)
        if length < 4:
            parts.append(text[here])
            here += 1
        else:
            parts.append((back, length))
            here += length
    return parts


def unpack(parts):
    text = ""
    for part in parts:
        if isinstance(part, str):
            text += part
        else:
            back, length = part
            for _ in range(length):
                text += text[-back]
    return text


if __name__ == "__main__":
    print(pack("snow, snow, snow, snow"))
    print(unpack(["n", "a", (2, 6)]))

    log = Path("hut.txt").read_text(encoding="utf-8")
    parts = pack(log)
    assert unpack(parts) == log
    pointers = [part for part in parts if isinstance(part, tuple)]
    print(f"the log: {len(log)} characters, {len(parts)} parts, {len(pointers)} of them pointers")
