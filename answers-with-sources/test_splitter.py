"""The splitter in Rust must find the same words as the Python version. Build it first: make"""
import sys
import unicodedata

import pytest

import text


def test_library_is_used():
    # Without it Aimee would still work, only slower, and nobody would notice.
    assert text.LIBRARY is not None, "bin/splitter.so is missing: run make first"


@pytest.mark.skipif(unicodedata.unidata_version != "16.0.0", reason="the Rust tables are from Unicode 16")
@pytest.mark.parametrize("shape", ["{}", "a{}b", "a{}", "{}a", "a{}\u0301"])
def test_every_character(shape):
    different = set()
    for start in range(0, sys.maxunicode + 1, 256):
        examples = [shape.format(chr(code)) for code in range(start, start + 256)]
        # 256 characters at once, and one by one only where something differs.
        together = " ".join(examples)
        if text.split(together) != text.python_split(together):
            different |= {ascii(e) for e in examples if text.split(e) != text.python_split(e)}
    assert sorted(different) == []


@pytest.mark.parametrize("example", ["", " ", "Straße, STRASSE!", "Cafe\u0301 café", "\ud800 half a character"])
def test_edges(example):
    assert text.split(example) == text.python_split(example)
