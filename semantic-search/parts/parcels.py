# Adds invented notes about parcels to a folder, all alike except for a few details, and writes twenty
# questions about their numbers: python3 parts/parcels.py FOLDER NUMBER > questions.tsv
import sys
from pathlib import Path
from random import Random

NAMES = "Ines Oskar Thea Bruno Lotte Emil Jana Ulf Noor Kaja Selma Birte".split()
THINGS = ["a lamp", "garden shears", "a winter coat", "two books", "coffee", "running shoes", "a puzzle", "a kettle"]
PLACES = ["with the neighbors", "at the shop on Mill Street", "behind the bins", "in the hall", "at the bakery"]

folder, number = Path(sys.argv[1]), int(sys.argv[2])
chance = Random(1)
folder.mkdir(exist_ok=True)
print("question\twords\tnotes")
for count, code in enumerate(chance.sample(range(10_000, 100_000), number)):
    name = f"parcel-{count:05}.txt"
    text = (f"Parcel for {chance.choice(NAMES)}\n\n"
            f"Number {code}, {chance.choice(THINGS)}. It is {chance.choice(PLACES)}.\n")
    (folder / name).write_text(text, encoding="utf-8")
    if count < 20:
        print(f"Where is parcel {code}?\t{code}\t{name}")
