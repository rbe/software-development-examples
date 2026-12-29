# Two ways to keep answers, and the note that one of them overlooks: python3 trials/kept.py
import json
from hashlib import sha256

notes = {"bellows.txt": "The bellows hiss.", "pipes.txt": "Two pipes are out of tune."}


def search(word):
    return [name for name, text in notes.items() if word in text.lower()]


kept = {}  # for each question, the names of the notes in the answer


def ask(word):
    if word not in kept:
        kept[word] = search(word)
    return kept[word]


def change(name, text):
    notes[name] = text
    for word, names in list(kept.items()):
        if name in names:
            del kept[word]


def state():
    """A name for the notes as they are now, made from their content."""
    return sha256(json.dumps(notes, sort_keys=True).encode()).hexdigest()[:8]


named = {}


def ask_named(word):
    key = word, state()
    if key not in named:
        named[key] = search(word)
    return named[key]


print("at first:", ask("bellows"), ask_named("bellows"), state())
change("bellows.txt", "Repaired.")
print("changed: ", ask("bellows"), ask_named("bellows"), state())
change("spring.txt", "Order leather for the bellows.")
print("new note:", ask("bellows"), ask_named("bellows"), state())
print("kept:    ", len(kept), "and", len(named))
