# rank() in one piece, with comments: after the ideas of John Ousterhout.
from math import log

from index import lookup
from model import Hit
from notes import title_of
from ranking import correct
from text import split

__all__ = ["correct", "rank"]


def rank(notes: dict[str, str], index: dict[str, set[str]], words: list[str]) -> list[Hit]:
    """Return a hit for each note that has all the words, the best one first.

    The words must come from split(), like those in the index. Equal scores
    are ordered by name. Without words, or without a note, the list is empty.
    """
    names = lookup(index, words)
    # Without a hit, a word may be missing from the index and have no rarity.
    if len(names) == 0:
        return []

    # A word that is in every note gets 0, a word in a single note the most.
    rarity = {word: log(len(notes) / len(index[word])) for word in words}

    hits = []
    for name in names:
        found = split(notes[name])
        # The share of the text and not the number, or long notes would always win.
        score = sum([found.count(word) / len(found) * rarity[word] for word in words])
        hits.append(Hit(name, score, title_of(notes[name])))

    # The names come from a set, and its order can change with every start.
    return sorted(hits, key=lambda hit: (-hit.score, hit.source))
