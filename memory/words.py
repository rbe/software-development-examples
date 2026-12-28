# Splits standard input with text.py, one word per line, to compare it with split.rs.
import sys

from text import split

for word in split(sys.stdin.read()):
    print(word)
