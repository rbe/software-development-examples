# Makes a folder with as many invented reports as you like, from the words of the collection.
import sys
from datetime import date, timedelta
from pathlib import Path
from random import Random

folder = Path(sys.argv[1])
number = int(sys.argv[2])
words = []
for path in sorted(Path("collection").iterdir()):
    if path.suffix in (".txt", ".md"):
        words += path.read_text(encoding="utf-8").split()
chance = Random(1)
folder.mkdir()
for day in range(number):
    name = f"{date(2015, 1, 1) + timedelta(days=day)}-report.txt"
    text = f"Report {day + 1}\n\n" + " ".join(chance.choices(words, k=300)) + "\n"
    (folder / name).write_text(text, encoding="utf-8")
