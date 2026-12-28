# Show the guests in the order in which a person would look for them.
import unicodedata


def sort_key(name):
    # Take the letters apart and leave out the accents.
    plain = ""
    for char in unicodedata.normalize("NFD", name):
        if unicodedata.category(char)[0] != "M":
            plain += char
    return plain.casefold()


with open("guests.txt", encoding="cp1252") as file:
    names = file.read().split()

for name in sorted(names, key=sort_key):
    print(name)
