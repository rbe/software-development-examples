"""The average of the temperatures on the cards."""
from pathlib import Path

numbers = [int(line) / 10 for line in Path("cards.txt").read_text().split()]
print("average", sum(numbers) / len(numbers))
