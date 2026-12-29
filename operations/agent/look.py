# Answers a question from a folder of notes: python3 agent/look.py collection "Who has the key?"
import sys

from agent import run
from files import Folder

RULES = "You answer questions from the notes in a folder. Use the tools. Name the files you used."

if __name__ == "__main__":
    print(run(sys.argv[2], RULES, Folder(sys.argv[1]).tools(), steps=8))
