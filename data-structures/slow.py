# The search of the last chapters, measured with more and more notes.
from many import make_notes
from measure import milliseconds
from text import normalize, split


def find(notes, word):
    wanted = normalize(word)
    hits = []
    for name, text in notes.items():
        if wanted in split(text):
            hits.append(name)
    return hits


if __name__ == "__main__":
    for number in (100, 1000, 10_000):
        notes = make_notes(number)
        print(number, "notes:", milliseconds(find, notes, "hail"), "ms")
