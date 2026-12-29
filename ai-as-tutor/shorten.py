def shorten(text, length):
    if len(text) <= length:
        return text
    return text[:length - 3] + "..."


note = "The soup needs less salt and more time."
short = shorten(note, 16)
print(short)
print(shorten("Buy milk", 16))
print(shorten("Café by the station", 7))
print(shorten("Buy milk", 2))
