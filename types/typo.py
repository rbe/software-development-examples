# Prints the title of a note, cut off after 20 characters.
import sys
from dataclasses import dataclass


@dataclass
class Note:
    title: str


def show(note):
    if len(note.title) > 20:
        print(note.title[:20] + "...")
    else:
        print(note.title)


show(Note(sys.argv[1]))
