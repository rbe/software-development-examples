# Aimee, step 8: the best hits come first, and a typo no longer spoils the search.
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from index import build
from model import Document, Note
from notes import date_of, entry_of, new_path, read_folder, save
from ranking import rank, similar
from text import split

USAGE = "Aimee knows these commands: [--notes FOLDER] add TEXT..., list, search WORD..., words"


def read_notes(folder: Path) -> dict[str, str]:
    notes, problems = read_folder(folder)
    for problem in problems:
        print("Skipped:", problem, file=sys.stderr)
    return notes


def add_note(folder: Path, text: str) -> str:
    note = " ".join(text.split())
    if note == "":
        sys.exit("A note needs some text. Nothing was saved.")

    # The file name begins with the date of the note, or else with today.
    title = note
    if date_of(note) is None:
        title = f"{date.today()} {note}"
    path = new_path(folder, title)
    save(path, note + "\n")
    return path.name


def count_words(notes: dict[str, str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for text in notes.values():
        for word in split(text):
            counts[word] = counts.get(word, 0) + 1
    return counts


def line_for(entry: Note | Document) -> str:
    match entry:
        case Note():
            return f"{entry.name}: {entry.title}"
        case Document():
            return f"{entry.name}: {entry.title} (document)"


def correct(index: dict[str, set[str]], words: list[str]) -> list[str]:
    corrected = []
    for word in words:
        if word not in index:
            close = similar(word, list(index))
            if len(close) == 1:
                print(f'No note has "{word}". Searching for "{close[0]}".')
                word = close[0]
            elif len(close) > 1:
                print(f'No note has "{word}". Similar words:', ", ".join(close))
        corrected.append(word)
    return corrected


def run(folder: Path, command: list[str]) -> None:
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
                print(number, line_for(entry_of(name, text)))

        case ["search", *words]:
            # The same split as in the index: "Terrace?" becomes "terrace".
            wanted = split(" ".join(words))
            if len(wanted) == 0:
                sys.exit("I need at least one word to search for.")
            notes = read_notes(folder)
            index = build(notes)
            hits = rank(notes, index, correct(index, wanted))
            for hit in hits:
                print(f"{hit.source}: {hit.excerpt}")
            print("Found:", len(hits))

        case ["words"]:
            counts = Counter(count_words(read_notes(folder)))
            for word, count in counts.most_common(10):
                print(count, word)

        case _:
            sys.exit(USAGE)


def main() -> None:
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
