# The folder of notes: read it, name new files, and write without losing anything.
import os
from datetime import date
from pathlib import Path

from model import Document, Note
from text import normalize


def read_folder(folder: Path) -> tuple[dict[str, str], list[str]]:
    # Returns the notes as a map from file name to text, and a list of problems.
    notes = {}
    problems = []
    for path in sorted(folder.iterdir()):
        if path.suffix in (".txt", ".md"):
            try:
                notes[path.name] = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as error:
                problems.append(f"{path.name}: {error}")
    return notes, problems


def title_of(text: str) -> str:
    return text.strip().split("\n")[0]


def date_of(text: str) -> date | None:
    # The date at the start, such as 2026-05-14, or None if there is none.
    start = text[:10]
    if len(start) != 10 or start[4] + start[7] != "--":
        return None
    try:
        return date.fromisoformat(start)
    except ValueError:
        return None


def entry_of(name: str, text: str) -> Note | Document:
    # A file whose name begins with a date is a note, every other one a document.
    day = date_of(name)
    if day is None:
        return Document(name, title_of(text), text)
    return Note(name, day, title_of(text), text)


def new_path(folder: Path, title: str) -> Path:
    # Only letters and digits, so that no character of a note leads to another folder.
    plain = ""
    for char in normalize(title):
        if char.isalnum():
            plain += char
        else:
            plain += " "
    name = "-".join(plain.split()[:7])[:60]
    path = folder / f"{name}.txt"
    number = 2
    while path.exists():
        path = folder / f"{name}-{number}.txt"
        number += 1
    return path


def save(path: Path, text: str) -> None:
    # Write a complete new file beside the old one, then switch in one step.
    temporary = path.with_name(path.name + ".tmp")
    try:
        with open(temporary, "w", encoding="utf-8") as file:
            file.write(text)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
    finally:
        # After a success, there is nothing left to remove.
        temporary.unlink(missing_ok=True)
