# How far does Python get alone? One line in python_split is different: python3 quick.py FOLDER
import sys
from pathlib import Path

import text
from bench import compare
from notes import read_folder


def quick_split(note: str) -> list[str]:
    words = []
    for part in text.normalize(note).split():
        # Most parts are letters and digits only, so there is nothing to cut off.
        word = part if part.isalnum() else text.trim(part)
        if word != "":
            words.append(word)
    return words


if __name__ == "__main__":
    texts = list(read_folder(Path(sys.argv[1]))[0].values())
    assert [quick_split(t) for t in texts] == [text.python_split(t) for t in texts]
    compare({
        "Python": lambda: [text.python_split(t) for t in texts],
        "quick": lambda: [quick_split(t) for t in texts],
        "Rust": lambda: [text.split(t) for t in texts],
    })
