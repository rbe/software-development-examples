# The best hits first, and words that are almost the wanted one.
from math import log

from index import lookup
from model import Hit
from notes import title_of
from text import split


def rank(notes: dict[str, str], index: dict[str, set[str]], words: list[str]) -> list[Hit]:
    hits = []
    for name in lookup(index, words):
        found = split(notes[name])
        score = 0.0
        for word in words:
            # How much of this note is the word, and how rare is it in all notes?
            share = found.count(word) / len(found)
            rarity = log(len(notes) / len(index[word]))
            score += share * rarity
        hits.append(Hit(source=name, score=score, excerpt=title_of(notes[name])))
    # Highest score first. Equal scores: by name, so that the order is always the same.
    return sorted(hits, key=lambda hit: (-hit.score, hit.source))


def distance(first: str, second: str) -> int:
    # row[j]: changes from the part of first read so far to the first j letters of second
    row = list(range(len(second) + 1))
    for i, letter in enumerate(first, start=1):
        above = row
        row = [i]
        for j, other in enumerate(second, start=1):
            replaced = above[j - 1]
            if letter != other:
                replaced += 1
            row.append(min(replaced, above[j] + 1, row[j - 1] + 1))
    return row[-1]


def similar(word: str, known_words: list[str]) -> list[str]:
    close = []
    for known in known_words:
        # The lengths are compared first, because that costs almost nothing.
        if abs(len(known) - len(word)) <= 1 and distance(word, known) == 1:
            close.append(known)
    return sorted(close)
