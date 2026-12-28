"""The splitter in Rust must find the same words as text.py. Build it first: make"""
import subprocess
from pathlib import Path
from shutil import which

from notes import read_folder
from text import split

HERE = Path(__file__).parent


def test_same_words_as_python():
    program = which(HERE / "bin" / "split")
    assert program, "bin/split is missing: run make first"
    notes, _ = read_folder(HERE / "collection")
    assert len(notes) == 40
    for name, text in notes.items():
        result = subprocess.run([program], input=text, capture_output=True, encoding="utf-8")
        assert result.stdout.split() == split(text), name
