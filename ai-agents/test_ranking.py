from index import build
from ranking import correct, rank

NOTES = {
    "a.txt": "Oven\n\nThe oven needs ten minutes more.",
    "b.txt": "Chairs\n\nThe blue chairs are in the cellar.",
    "c.txt": "Cellar\n\nThe cellar light is broken. The cellar key hangs outside.",
}
INDEX = build(NOTES)


def names(words):
    return [hit.source for hit in rank(NOTES, INDEX, words)]


def test_best_hit_comes_first():
    assert names(["cellar"]) == ["c.txt", "b.txt"]


def test_a_hit_has_all_words():
    assert names(["blue", "cellar"]) == ["b.txt"]


def test_nothing_to_find():
    assert names([]) == []
    assert names(["elephant"]) == []


def test_one_wrong_letter_is_corrected():
    words, messages = correct(INDEX, ["celar"])
    assert words == ["cellar"]
    assert messages == ['No note has "celar". Searching for "cellar".']


def test_equal_scores_are_ordered_by_name():
    notes = {f"{letter}.txt": "The same text." for letter in "hcfaebgd"}
    hits = rank(notes, build(notes), ["same"])
    assert [hit.source for hit in hits] == sorted(notes)
