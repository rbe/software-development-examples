# A small vector index: python3 parts/cells.py DATABASE
# How many of the ten nearest neighbors does it find, and with how much work?
import sqlite3
import sys
from array import array
from math import sumprod
from random import Random

CELLS = 50


def nearest(wanted, vectors, among, count):
    return sorted(among, key=lambda i: -sumprod(wanted, vectors[i]))[:count]


def build(vectors, chance):
    centers = chance.sample(vectors, CELLS)
    cells = [[] for _ in centers]
    for i, vector in enumerate(vectors):
        cells[nearest(vector, centers, range(CELLS), 1)[0]].append(i)
    return centers, cells


def main():
    # A vector is stored as four bytes for each number, which is what array("f") reads.
    rows = sqlite3.connect(sys.argv[1]).execute("SELECT vector FROM vectors")
    vectors = [array("f", row[0]) for row in rows]
    chance = Random(1)
    centers, cells = build(vectors, chance)
    questions = chance.sample(vectors, 50)
    truth = [set(nearest(q, vectors, range(len(vectors)), 10)) for q in questions]
    print(f"{len(vectors)} vectors in {CELLS} cells")
    for opened in (1, 3, 10, CELLS):
        found = compared = 0
        for question, right in zip(questions, truth):
            among = [i for cell in nearest(question, centers, range(CELLS), opened) for i in cells[cell]]
            found += len(right & set(nearest(question, vectors, among, 10)))
            compared += CELLS + len(among)
        print(f"{opened:2} cells: {found / len(questions):4.1f} of 10 found, {compared // len(questions):4} comparisons")


if __name__ == "__main__":
    main()
