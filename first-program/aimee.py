# Aimee, step 1: put one note into a text file.

print("What should I remember?")
note = input("> ")

# "a" means append: add at the end, keep what is there.
with open("notes.txt", "a", encoding="utf-8") as file:
    file.write(note + "\n")

print("Noted:", note)
