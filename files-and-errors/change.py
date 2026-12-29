# FAULTY on purpose: overwrites the only copy of the notes.
import sys
import time

old, new = sys.argv[1:]
with open("notes.txt", encoding="utf-8") as file:
    notes = file.readlines()

with open("notes.txt", "w", encoding="utf-8") as file:
    for number, note in enumerate(notes, start=1):
        file.write(note.replace(old, new))
        print("Line", number)
        time.sleep(1)
