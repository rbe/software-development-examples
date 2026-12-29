# Replace a text in all notes of a folder: python3 change_all.py FOLDER OLD NEW
import sys
from pathlib import Path

from notes import read_folder, save

if len(sys.argv) != 4 or sys.argv[2] == "":
    sys.exit("Usage: python3 change_all.py FOLDER OLD NEW")
folder = Path(sys.argv[1])
old, new = sys.argv[2:]

notes, problems = read_folder(folder)
if problems:
    sys.exit("Nothing was changed. First repair " + ", ".join(problems))
for name, text in notes.items():
    if old in text:
        save(folder / name, text.replace(old, new))
        print("Changed:", name)
