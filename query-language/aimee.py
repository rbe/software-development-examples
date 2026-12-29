# Aimee, step 10: a query such as "terrace and not winter" goes to a program in Go.
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from shutil import which

from index import build
from model import Document, Note
from notes import date_of, entry_of, new_path, read_folder, save
from ranking import correct, order
from text import normalize, split

USAGE = """Usage: python3 aimee.py [--notes FOLDER] COMMAND
  add [TEXT...]   store a note, with today's date if it has none
  list            list all notes
  search WORD...  find notes, the best first
  words           count the most frequent words"""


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


def words_of(query: str) -> list[str]:
    # The words to search for, without the words of the language itself.
    return [word for word in split(query) if word not in ("and", "or", "not") and ":" not in word]


def ask(folder: Path, query: str) -> list[str]:
    # Returns the names of the notes that match.
    program = which(Path(__file__).parent / "bin" / "aimee-query")
    if program is None:
        sys.exit("Build the query program first: go build -o bin/ ./cmd/aimee-query")
    result = subprocess.run([program, str(folder), query], capture_output=True, encoding="utf-8")
    if result.returncode != 0:
        sys.exit(result.stderr.rstrip())
    return result.stdout.splitlines()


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
            query = normalize(" ".join(words))
            if query.strip() == "":
                sys.exit("I need at least one word to search for.")
            notes = read_notes(folder)
            index = build(notes)
            wanted = words_of(query)
            corrected, messages = correct(index, wanted)
            for old, new in zip(wanted, corrected):
                query = re.sub(rf"\b{re.escape(old)}\b", lambda _: new, query)
            for message in messages:
                print(message)
            hits = order(notes, index, ask(folder, query), corrected)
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
