import pytest

from text import split


def test_split_cuts_off_punctuation():
    assert split("Ladder, shed!") == ["ladder", "shed"]


@pytest.mark.parametrize("text, expected", [
    ("", []),
    ("... !", []),
    ("don't", ["don't"]),
    ("Straße STRASSE", ["strasse", "strasse"]),
    ("caf\u00e9 cafe\u0301", ["caf\u00e9", "caf\u00e9"]),
])
def test_split_at_the_edges(text, expected):
    assert split(text) == expected
