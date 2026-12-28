# Aimee, step 2: take one note, refuse an empty one, count them all.
import sys

if len(sys.argv) > 1:
    # Everything after the name of the program is the note.
    note = ""
    for word in sys.argv[1:]:
        note = note + " " + word
else:
    print("What should I remember?")
    note = input("> ")

# Cut spaces off both ends. A note of spaces only is empty too.
note = note.strip()
if note == "":
    sys.exit("A note needs some text. Nothing was saved.")

# "a" means append: add at the end, keep what is there.
with open("notes.txt", "a", encoding="utf-8") as file:
    file.write(note + "\n")

print("Noted:", note)

# Step 1 accepted empty notes, so the file may have empty lines.
count = 0
with open("notes.txt", encoding="utf-8") as file:
    for line in file:
        if line.strip() != "":
            count += 1

print("Notes so far:", count)
