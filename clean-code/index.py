# The inverted index: for every word, the names of the notes that contain it.
from text import split


def build(notes: dict[str, str]) -> dict[str, set[str]]:
    index: dict[str, set[str]] = {}
    for name, text in notes.items():
        for word in split(text):
            if word not in index:
                index[word] = set()
            index[word].add(name)
    return index


def lookup(index: dict[str, set[str]], words: list[str]) -> set[str]:
    # The words must come from split(), like those in the index.
    if len(words) == 0:
        return set()
    # A copy, so that nobody can change the index through the answer.
    names = index.get(words[0], set()).copy()
    for word in words[1:]:
        names = names & index.get(word, set())
    return names
