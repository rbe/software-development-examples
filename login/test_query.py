# The way from Python to the query program and back. Build it before: go build -o bin/ ./cmd/aimee-query
import pytest

from aimee import ask
from index import lookup
from test_aimee import aimee
from test_questions import COLLECTION, INDEX
from text import split


def test_plain_words_find_the_same_as_before():
    lines = (COLLECTION / "questions.tsv").read_text(encoding="utf-8").splitlines()[1:]
    assert len(lines) == 20
    for line in lines:
        words = line.split("\t")[1]
        assert set(ask(COLLECTION, words)) == lookup(INDEX, split(words))


def test_terrace_but_not_in_winter():
    found = aimee(COLLECTION, "search", "terrace and not winter")
    assert "winter-terrace" not in found.stdout
    assert "Found: 2" in found.stdout


def test_a_mistake_is_shown():
    result = aimee(COLLECTION, "search", "terrace and and winter")
    assert result.returncode == 1
    assert "character 13" in result.stderr
