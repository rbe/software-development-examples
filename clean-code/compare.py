# Compares ranking.py with an older version of it: the same questions, the same answers?
import sys
from importlib import import_module
from itertools import combinations
from pathlib import Path

from index import build
from notes import read_folder

old = import_module(sys.argv[1])
new = import_module("ranking")
notes, problems = read_folder(Path("collection"))
index = build(notes)

# Every word, every pair of words from one note, and every word without its second letter.
searches = {(word,) for word in index}
for text in notes:
    in_note = sorted(word for word in index if text in index[word])
    searches.update(combinations(in_note, 2))
searches.update((word[0] + word[2:],) for word in index if len(word) > 2)


def answer(module, words):
    corrected, messages = module.correct(index, list(words))
    hits = module.rank(notes, index, corrected)
    return messages, [(hit.source, hit.excerpt, round(hit.score, 12)) for hit in hits]


different = [words for words in sorted(searches) if answer(old, words) != answer(new, words)]
for words in different[:3]:
    print("Different:", *words)
print(f"{len(searches)} searches, {len(different)} different")
