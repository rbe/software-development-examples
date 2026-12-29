# The best hits first, and words that are almost the wanted one.
# Every function here is pure: it only calculates a result from its inputs.
from math import log

from index import lookup
from model import Hit
from notes import title_of
from text import split


def score(text: str, words: list[str], rarity: dict[str, float]) -> float:
    """Say how well a text fits: the share of each word in it, times its rarity."""
    found = split(text)
    return sum([found.count(word) / len(found) * rarity[word] for word in words])


def best_first(hit: Hit) -> tuple[float, str]:
    # Equal scores: by name. The names come from a set,
    # and its order can change with every start.
    return (-hit.score, hit.source)


def order(notes: dict[str, str], index: dict[str, set[str]], names: list[str], words: list[str]) -> list[Hit]:
    """Return a hit for each of these notes, the best one first."""
    # A word that is in no note says nothing about the order.
    known = [word for word in words if word in index]
    rarity = {word: log(len(notes) / len(index[word])) for word in known}
    hits = [Hit(name, score(notes[name], known, rarity), title_of(notes[name])) for name in names]
    return sorted(hits, key=best_first)


def rank(notes: dict[str, str], index: dict[str, set[str]], words: list[str]) -> list[Hit]:
    """Return a hit for each note that has all the words, the best one first.

    The words must come from split(), like those in the index.
    """
    return order(notes, index, list(lookup(index, words)), words)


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
