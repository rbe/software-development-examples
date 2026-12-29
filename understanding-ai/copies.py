# How many invented notes are word-for-word copies of a real one?
import random
from pathlib import Path

from notes import read_folder
from wordmodel import body_of, learn, write

notes, _ = read_folder(Path("collection"))
bodies = [body_of(text) for text in notes.values()]
known = {" ".join(body.split()) for body in bodies}
for size in (1, 2, 3):
    counts = learn(bodies, size)
    random.seed(1)
    copies = [write(counts, size, 1.0) in known for _ in range(1000)]
    print(size, "words before:", sum(copies), "of 1000")
