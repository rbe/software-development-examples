# How similar is a text to others? python3 parts/similar.py TEXT OTHER...
# The service from embed/ must be running.
import json
import os
import sys
from math import sqrt
from urllib.request import Request, urlopen

SERVICE = os.environ.get("AIMEE_EMBED", "http://127.0.0.1:8060")


def vector(text: str) -> list[float]:
    body = json.dumps({"text": text}).encode()
    with urlopen(Request(SERVICE + "/question", body), timeout=60) as answer:
        return json.load(answer)["vector"]


def similarity(a: list[float], b: list[float]) -> float:
    product = sum(x * y for x, y in zip(a, b, strict=True))
    return product / (length(a) * length(b))


def length(a: list[float]) -> float:
    return sqrt(sum(x * x for x in a))


if __name__ == "__main__":
    wanted = vector(sys.argv[1])
    print(len(wanted), "numbers:", *(f"{number:.3f}" for number in wanted[:4]), "...")
    for text in sys.argv[2:]:
        print(f"{similarity(wanted, vector(text)):.2f}  {text}")
