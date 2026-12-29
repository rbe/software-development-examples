# The folder of notes: read it, name new files, and write without losing anything.
import os

from text import normalize


def read_folder(folder):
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


def title_of(text):
    return text.strip().split("\n")[0]


def date_of(text):
    # The date at the start, such as 2026-05-14, or "" if there is none.
    start = text[:10]
    digits = start[:4] + start[5:7] + start[8:]
    if len(digits) == 8 and digits.isdigit() and start[4] + start[7] == "--":
        return start
    return ""


def new_path(folder, title):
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


def save(path, text):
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
