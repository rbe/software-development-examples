# Puts more and more other notes around the beer garden: does its vector still say "garden"?
# python3 parts/diluted.py FOLDER, with the service from embed/ running
import sys
from pathlib import Path
from urllib.error import HTTPError

from similar import similarity, vector

folder = Path(sys.argv[1])
garden = (folder / "2026-05-14-beer-garden.txt").read_text(encoding="utf-8")
others = [path.read_text(encoding="utf-8") for path in sorted(folder.glob("2026-0[78]-*.txt"))]
question = vector("sitting outside by the river")
for number in (0, 1, 3, 7, 10, 40):
    before, after = others[:number // 2], (others * 4)[number // 2:number]
    text = "\n".join([*before, garden, *after])
    try:
        print(f"{number:2} other notes, {len(text):4} characters: {similarity(question, vector(text)):.2f}")
    except HTTPError as error:
        print(f"{number:2} other notes, {len(text):4} characters: refused, status {error.code}")
