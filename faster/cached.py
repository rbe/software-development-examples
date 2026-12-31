# The solution of the exercise: trim remembers its answers. python3 cached.py FOLDER
import sys
from functools import cache
from pathlib import Path

import text
from bench import compare
from notes import read_folder
from quick import quick_split

trim = cache(text.trim)


def cached_split(note: str) -> list[str]:
    words = []
    for part in text.normalize(note).split():
        word = trim(part)
        if word != "":
            words.append(word)
    return words


if __name__ == "__main__":
    texts = list(read_folder(Path(sys.argv[1]))[0].values())
    assert [cached_split(t) for t in texts] == [text.python_split(t) for t in texts]
    print(trim.cache_info())
    compare({
        "Python": lambda: [text.python_split(t) for t in texts],
        "quick": lambda: [quick_split(t) for t in texts],
        "cached": lambda: [cached_split(t) for t in texts],
        "Rust": lambda: [text.split(t) for t in texts],
    })
