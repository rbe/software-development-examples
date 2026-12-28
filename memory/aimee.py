# Aimee, step 5: a folder of notes, and messages that help when something fails.
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from notes import date_of, new_path, read_folder, save, title_of
from text import normalize, split

USAGE = "Aimee knows these commands: [--notes FOLDER] add TEXT..., list, find WORD, words"


def read_notes(folder):
    notes, problems = read_folder(folder)
    for problem in problems:
        print("Skipped:", problem, file=sys.stderr)
    return notes


def add_note(folder, text):
    note = " ".join(text.split())
    if note == "":
        sys.exit("A note needs some text. Nothing was saved.")

    # The file name begins with the date of the note, or else with today.
    title = note
    if date_of(note) == "":
        title = f"{date.today()} {note}"
    path = new_path(folder, title)
    save(path, note + "\n")
    return path.name


def find(notes, word):
    wanted = normalize(word)
    hits = []
    for name, text in notes.items():
        if wanted in split(text):
            hits.append(name)
    return hits


def count_words(notes):
    counts = {}
    for text in notes.values():
        for word in split(text):
            counts[word] = counts.get(word, 0) + 1
    return counts


def run(folder, command):
    match command:
        case ["add", *words]:
            # Read first: a missing folder shows before anybody types a note.
            count = len(read_notes(folder))
            if len(words) == 0:
                text = input("What should I remember? ")
            else:
                text = " ".join(words)
            print("Noted in", add_note(folder, text))
            print("Notes so far:", count + 1)

        case ["list"]:
            # The names begin with the date, so they are already in order.
            for number, (name, text) in enumerate(read_notes(folder).items(), start=1):
                print(number, f"{name}: {title_of(text)}")

        case ["find", word]:
            # Accept exactly one word, also when there are quotes around several.
            wanted = split(word)
            if len(wanted) != 1:
                sys.exit("I can look for one word at a time.")
            notes = read_notes(folder)
            hits = find(notes, wanted[0])
            for name in hits:
                print(f"{name}: {title_of(notes[name])}")
            print("Found:", len(hits))

        case ["words"]:
            counts = Counter(count_words(read_notes(folder)))
            for word, count in counts.most_common(10):
                print(count, word)

        case _:
            sys.exit(USAGE)


def main():
    match sys.argv[1:]:
        case ["--notes", name, *command]:
            folder = Path(name)
        case command:
            folder = Path("notes")

    try:
        run(folder, command)
    except EOFError:
        sys.exit("\nThe input ended. Nothing was saved.")
    except FileNotFoundError:
        sys.exit(f"I cannot find the folder {folder}. Make it with mkdir, or name another one with --notes.")
    except OSError as error:
        sys.exit(f"That did not work: {error}")


if __name__ == "__main__":
    main()
