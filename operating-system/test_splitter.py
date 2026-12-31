"""The two splitters in Rust must find the same words as the Python version. Build them first: make"""
import subprocess
import sys
import unicodedata
from pathlib import Path
from shutil import which

import pytest

import text
from notes import read_folder

HERE = Path(__file__).parent


def test_program_finds_the_same_words():
    program = which(HERE / "bin" / "split")
    assert program, "bin/split is missing: run make first"
    notes, _ = read_folder(HERE / "collection")
    assert len(notes) == 40
    for name, note in notes.items():
        result = subprocess.run([program], input=note, capture_output=True, encoding="utf-8")
        assert result.stdout.split() == text.python_split(note), name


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
