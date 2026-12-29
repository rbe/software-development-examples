# Questions with known answers: the parts of the search work together on the collection.
from pathlib import Path

import pytest

from index import build
from notes import read_folder
from ranking import rank
from text import split

COLLECTION = Path(__file__).parent / "collection"
NOTES, PROBLEMS = read_folder(COLLECTION)
INDEX = build(NOTES)

# A search by words cannot answer these. They need the meaning.
NOT_YET = ["terrace river", "café terrace", "emil telescope"]


def questions():
    lines = (COLLECTION / "questions.tsv").read_text(encoding="utf-8").splitlines()
    cases = []
    for line in lines[1:]:
        _, words, names = line.split("\t")
        marks = []
        if words in NOT_YET:
            marks = [pytest.mark.xfail(strict=True)]
        cases.append(pytest.param(words, set(names.split()), marks=marks, id=words))
    return cases


def test_the_collection_is_complete():
    assert len(NOTES) == 40
    assert PROBLEMS == []
    assert len(questions()) == 20


@pytest.mark.parametrize("words, expected", questions())
def test_question(words, expected):
    hits = rank(NOTES, INDEX, split(words))
    assert {hit.source for hit in hits} == expected
