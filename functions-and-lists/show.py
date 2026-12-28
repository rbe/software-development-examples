# Read all notes into a list, then show them.
notes = []
with open("notes.txt", encoding="utf-8") as file:
    for line in file:
        note = line.strip()
        if note != "":
            notes.append(note)

for number, note in enumerate(notes, start=1):
    print(number, note)
