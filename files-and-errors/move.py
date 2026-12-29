# Move each line of notes.txt into a file of its own. notes.txt stays as it is.
import sys
from pathlib import Path

from notes import new_path, read_folder, save

folder = Path("notes")
folder.mkdir(exist_ok=True)
notes, problems = read_folder(folder)
if notes or problems:
    sys.exit("The folder notes is not empty. Nothing was moved.")

with open("notes.txt", encoding="utf-8") as file:
    for line in file:
        note = line.strip()
        if note != "":
            path = new_path(folder, note)
            save(path, note + "\n")
            print(path.name)
