# Measures how good each way to search is: python3 clients/evaluate.py collection/questions.tsv
# aimeed must be running with these notes. AIMEE_SESSION is the value of the cookie "session" from a login.
import csv
import json
import os
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SERVICE = os.environ.get("AIMEE_SERVICE", "http://127.0.0.1:8080")
SESSION = os.environ.get("AIMEE_SESSION", "")
SHOWN = 5  # nobody reads further, and a language model will not get more either


def search(text: str, way: str) -> list[str]:
    address = f"{SERVICE}/search?{urlencode({'q': text, 'by': way})}"
    with urlopen(Request(address, headers={"Cookie": f"session={SESSION}"}), timeout=60) as response:
        return [hit["source"] for hit in json.load(response)["hits"][:SHOWN]]


def judge(found: list[str], right: set[str]) -> tuple[bool, int]:
    """Say whether a right note comes first, and how many right ones are among those found."""
    return found[:1] != [] and found[0] in right, len(right & set(found))


def main() -> None:
    with open(sys.argv[1], encoding="utf-8", newline="") as file:
        questions = list(csv.DictReader(file, delimiter="\t"))
    print(f"{'way':8} {'typed in':9} {'first':>7} {'recall':>8} {'precision':>10}")
    for way, column in (("best", "words"), ("best", "question"), ("words", "question"),
                        ("meaning", "question"), ("both", "question")):
        first = hits = shown = wanted = 0
        for question in questions:
            right = set(question["notes"].split())
            found = search(question[column], way)
            is_first, number = judge(found, right)
            first, hits = first + is_first, hits + number
            shown, wanted = shown + len(found), wanted + len(right)
            if not is_first and "--misses" in sys.argv:
                print(f"    {question[column]} -> {', '.join(found) or 'nothing'}")
        print(f"{way:8} {column:9} {first:>4}/{len(questions)} {hits:>5}/{wanted} {hits:>6}/{shown}")


if __name__ == "__main__":
    main()
