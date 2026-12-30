"""Lets a deck of cards fall, picks it up, and sorts it by the numbers in columns 73 to 80."""
import random
from pathlib import Path

cards = Path("mean.f").read_text().splitlines()
fallen = cards[:]
random.Random(1964).shuffle(fallen)

print("picked up from the floor:")
for card in fallen[:4]:
    print("  ", card[:40].rstrip())

sorted_again = sorted(fallen, key=lambda card: card[72:80])
print("sorted, and as before:", sorted_again == cards)
