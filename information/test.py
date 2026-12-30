"""`python3 surprise.py`; `python3 huffman.py`; `python3 repeats.py`; `python3 sizes.py`; `python3 careful.py`; `python3 notice.py`; `python3 hamming.py`; `python3 radio.py`; `python3 one_letter.py`; `python3 spread.py`"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
failures = []

OUTPUTS = {
    "surprise.py": """always a: 0.00
a or b: 1.00
eight different: 3.00
the log: 4.56
""",
    "huffman.py": """'n' 01
'a' 11
'e' 000
'r' 001
'b' 101
' ' 1000
'd' 1001
10111011101111000101001000111001 32
banana bread
the log: 10721 bytes, 6166 after coding, 4.60 bits each
""",
    "repeats.py": """['s', 'n', 'o', 'w', ',', ' ', (6, 16)]
nananana
the log: 10721 characters, 859 parts, 522 of them pointers
""",
    "notice.py": """temperature -7 wind west 4 | parity 1 | sum 59 | CRC a97e235c
temperature -7 wind west 5 | parity 0 | sum 60 | CRC de7913ca
temperature -7 wind west 7 | parity 1 | sum 62 | CRC 307772e6
temperature -4 wind west 7 | parity 1 | sum 59 | CRC 8dbd1e28
""",
    "hamming.py": """sent     [0, 1, 1, 0, 0, 1, 1] 0
received [0, 1, 1, 0, 1, 1, 1] 5
repaired [1, 0, 1, 1]
two wrong [1, 1, 1, 0, 1, 1, 1] 4 [1, 1, 1, 1]
""",
    "one_letter.py": """make_codes ''
safe_codes 'aaaa'
make_codes 'banana bread'
safe_codes 'banana bread'
""",
    "spread.py": """in order: False
spread:   True
""",
}


def check(name, expected, found):
    if expected != found:
        failures.append(name)
    print("ok    " if expected == found else "FAILED", name)
    if expected != found:
        print(f"  expected: {expected!r}\n  found:    {found!r}")


def python(folder, name):
    return subprocess.run([sys.executable, name], cwd=folder, capture_output=True, encoding="utf-8", timeout=120,
                          env={**os.environ, "PYTHONUTF8": "1"}).stdout


def sizes(folder):
    """Another version of zlib packs a little differently, so compare roughly."""
    rows = {line.split(":")[0]: list(map(int, re.findall(r"\d+", line.split(":")[1]))) for line in python(folder, "sizes.py").splitlines()}
    check("sizes: the log shrinks to about a ninth", True, rows["the log"][1] < 10721 / 7 and rows["the log"][2] < 10721 / 7)
    for name in ("random bytes", "the log, twice packed"):
        check(f"sizes: {name} grow", True, all(size > rows[name][0] for size in rows[name][1:]))
    check("sizes: zeros nearly vanish", True, rows["zeros"][1] < 200)
    lines = python(folder, "careful.py").splitlines()
    check("careful.py", ["b'a note'", "refused: more than 1000000 bytes"], [lines[0], lines[2]])
    check("careful.py: the bomb is small", True, int(lines[1].split()[0]) < 200_000)


def codes():
    from huffman import decode, encode, make_codes
    from repeats import pack, unpack
    from hamming import protect, repair
    random = Random(2)
    texts = ["".join(random.choice("abc de") for _ in range(random.randint(2, 60))) + "xy" for _ in range(200)]
    check("Huffman: 200 texts come back", texts, [decode(encode(text, make_codes(text)), make_codes(text)) for text in texts])
    check("repeats: 200 texts come back", texts, [unpack(pack(text)) for text in texts])
    messages = [[n >> 3 & 1, n >> 2 & 1, n >> 1 & 1, n & 1] for n in range(16)]
    wrong = 0
    for message in messages:
        for place in range(7):
            seven = protect(message)
            seven[place] ^= 1
            wrong += repair(seven) != message
    check("Hamming: every single error is repaired", 0, wrong)


def radio(folder):
    from radio import line, protect_all, repair_all, to_bits, to_bytes, unpack
    log = (folder / "hut.txt").read_bytes()
    check("radio: plain", "plain: 10721 bytes sent, 47 characters wrong", python(folder, "radio.py").splitlines()[0])
    packed = to_bits(zlib.compress(log))
    protected = protect_all(packed)
    for chance, enough in ((1 / 2000, range(30, 41)), (1 / 500, range(20, 40)), (1 / 100, range(0, 2))):
        alone = sum(unpack(to_bytes(line(packed, chance, seed))) == log for seed in range(40))
        safe = sum(unpack(to_bytes(repair_all(line(protected, chance, seed)))) == log for seed in range(40))
        check(f"radio: 40 messages with a chance of {chance}", (True, True), (alone <= 2, safe in enough))


with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy)
    os.chdir(copy)
    sys.path.insert(0, str(copy))
    for name, expected in OUTPUTS.items():
        check(name, expected, python(copy, name))
    sizes(copy)
    codes()
    radio(copy)
    os.chdir(HERE)
sys.exit(f"{len(failures)} failed" if failures else 0)
