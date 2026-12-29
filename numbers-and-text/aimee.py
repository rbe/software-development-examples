# Aimee, step 4: find words however they are written, and list notes by date.
import sys
from collections import Counter

from text import normalize, split

USAGE = "Aimee knows these commands: add TEXT..., list, find WORD, words"


def read_notes():
    # Step 1 accepted empty notes, so the file may have empty lines.
    notes = []
    with open("notes.txt", encoding="utf-8") as file:
        for line in file:
            note = line.strip()
            if note != "":
                notes.append(note)
    return notes


def add_note(text):
    # One line of the file is one note, so a line break becomes a space.
    note = " ".join(text.split())
    if note == "":
        sys.exit("A note needs some text. Nothing was saved.")

    # "a" means append: add at the end, keep what is there.
    with open("notes.txt", "a", encoding="utf-8") as file:
        file.write(note + "\n")
    return note


def date_of(note):
    # The date at the start, such as 2026-05-14, or "" if there is none.
    start = note[:10]
    digits = start[:4] + start[5:7] + start[8:]
    if len(digits) == 8 and digits.isdigit() and start[4] + start[7] == "--":
        return start
    return ""


def find(notes, word):
    wanted = normalize(word)
    hits = []
    for note in notes:
        if wanted in split(note):
            hits.append(note)
    return hits


def count_words(notes):
    counts = {}
    for note in notes:
        for word in split(note):
            counts[word] = counts.get(word, 0) + 1
    return counts


def main():
    match sys.argv[1:]:
        case ["add", *words]:
            if len(words) == 0:
                text = input("What should I remember? ")
            else:
                text = " ".join(words)
            print("Noted:", add_note(text))
            print("Notes so far:", len(read_notes()))

        case ["list"]:
            # Notes without a date come first, in the order of the file.
            notes = sorted(read_notes(), key=date_of)
            for number, note in enumerate(notes, start=1):
                print(number, note)

        case ["find", word]:
            # Accept exactly one word, also when there are quotes around several.
            wanted = split(word)
            if len(wanted) != 1:
                sys.exit("I can look for one word at a time.")
            hits = find(read_notes(), wanted[0])
            for note in hits:
                print(note)
            print("Found:", len(hits))

        case ["words"]:
            counts = Counter(count_words(read_notes()))
            for word, count in counts.most_common(10):
                print(count, word)

        case _:
            sys.exit(USAGE)


if __name__ == "__main__":
    main()
