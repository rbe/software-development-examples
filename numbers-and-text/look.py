# Look at a text the way the machine does: one character per line.
import sys
import unicodedata

for char in " ".join(sys.argv[1:]):
    code = f"U+{ord(char):04X}"
    data = char.encode("utf-8").hex(" ")
    print(code, data, unicodedata.name(char, "no name"), sep="  ")
