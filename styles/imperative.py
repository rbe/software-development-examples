# The small search, imperative: steps that change variables.
import sys
from pathlib import Path

from notes import read_folder
from text import split

notes, _ = read_folder(Path("collection"))
wanted = split(" ".join(sys.argv[1:]))

hits = []
for name, text in notes.items():
    found = split(text)
    count = 0
    complete = True
    for word in wanted:
        if word not in found:
            complete = False
        count += found.count(word)
    if complete:
        hits.append((-count, name))

hits.sort()
for count, name in hits:
    print(-count, name)
