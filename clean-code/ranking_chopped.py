# rank() in many tiny functions: too many, on purpose.
from math import log

from index import lookup
from model import Hit
from notes import title_of
from ranking import correct
from text import split

__all__ = ["correct", "rank"]


def rank(notes, index, words):
    names = lookup(index, words)
    if has_no_names(names):
        return []
    return sort_hits(make_hits(names, notes, index, words))


def has_no_names(names):
    return len(names) == 0


def make_hits(names, notes, index, words):
    return [make_hit(name, notes, index, words) for name in names]


def make_hit(name, notes, index, words):
    return Hit(name, score_note(name, notes, index, words), title_of(notes[name]))


def score_note(name, notes, index, words):
    return add_scores(split(notes[name]), notes, index, words)


def add_scores(found, notes, index, words):
    return sum([score_word(word, found, notes, index) for word in words])


def score_word(word, found, notes, index):
    return share_of(word, found) * rarity_of(word, notes, index)


def share_of(word, found):
    return found.count(word) / len(found)


def rarity_of(word, notes, index):
    return log(len(notes) / len(index[word]))


def sort_hits(hits):
    return sorted(hits, key=score_then_name)


def score_then_name(hit):
    return (-hit.score, hit.source)
