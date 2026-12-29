from math import log

from index import lookup
from model import Hit
from notes import title_of
from text import split


def rank(notes, index, words):
    names = lookup(index, words)
    if len(names) > 0:
        entries = []
        for name in names:
            found = split(notes[name])
            score = 0
            for word in words:
                count = 0
                for other in found:
                    if other == word:
                        count = count + 1
                rarity = log(len(notes) / len(index[word]))
                score = score + count / len(found) * rarity
            entries.append((-score, name, title_of(notes[name])))
        entries.sort()
        hits = []
        for entry in entries:
            hits.append(Hit(entry[1], -entry[0], entry[2]))
        return hits
    else:
        return []


def distance(first: str, second: str) -> int:
    """Count the letters to insert, delete or replace to turn first into second.

    >>> distance("celar", "cellar")
    1
    """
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
    """Return the known words that differ from word in one letter, sorted."""
    # The lengths are compared first, because that costs almost nothing.
    close = [known for known in known_words if abs(len(known) - len(word)) <= 1]
    return sorted([known for known in close if distance(word, known) == 1])


def correct(index: dict[str, set[str]], words: list[str]) -> tuple[list[str], list[str]]:
    """Return the words to search for, and what the user should be told."""
    corrected = []
    messages = []
    for word in words:
        if word not in index:
            close = similar(word, list(index))
            if len(close) == 1:
                messages.append(f'No note has "{word}". Searching for "{close[0]}".')
                word = close[0]
            elif len(close) > 1:
                several = ", ".join(close)
                messages.append(f'No note has "{word}". Similar words: {several}')
        corrected.append(word)
    return corrected, messages
