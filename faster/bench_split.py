# How long does it take to split all notes of a folder? python3 bench_split.py FOLDER
import sys
from pathlib import Path

import text
from bench import compare
from notes import read_folder

notes, _ = read_folder(Path(sys.argv[1]))
texts = list(notes.values())
if text.LIBRARY is None:
    sys.exit("bin/splitter.so is missing: run make first")
# A fast wrong answer is worth nothing, so look at the words first.
assert [text.split(t) for t in texts] == [text.python_split(t) for t in texts]

compare({
    "Python": lambda: [text.python_split(t) for t in texts],
    "Python again": lambda: [text.python_split(t) for t in texts],
    "Rust": lambda: [text.split(t) for t in texts],
})
