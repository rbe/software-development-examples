# A tiny language model: it counts which word follows which, and invents notes.
import random
import sys
from pathlib import Path

from notes import read_folder

START = "<start>"
END = "<end>"


def learn(texts, size):
    # For every group of `size` words: which word came next, and how often?
    counts = {}
    for text in texts:
        words = [START] * size + text.split() + [END]
        for i in range(size, len(words)):
            before = " ".join(words[i - size:i])
            following = counts.setdefault(before, {})
            following[words[i]] = following.get(words[i], 0) + 1
    return counts


def choose(following, temperature):
    if temperature == 0:
        return max(following, key=following.get)
    lots = [count ** (1 / temperature) for count in following.values()]
    return random.choices(list(following), lots)[0]


def write(counts, size, temperature):
    words = [START] * size
    while words[-1] != END and len(words) < 60:
        before = " ".join(words[-size:])
        words.append(choose(counts[before], temperature))
    return " ".join(word for word in words if word not in (START, END))


def body_of(text):
    # Without the first line, which is the title.
    return text.partition("\n")[2]


def main():
    folder = Path(sys.argv[1])
    size = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    temperature = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    notes, problems = read_folder(folder)
    for problem in problems:
        print(problem, file=sys.stderr)
    counts = learn([body_of(text) for text in notes.values()], size)
    random.seed(1)
    for number in range(6):
        print("-", write(counts, size, temperature))


if __name__ == "__main__":
    main()
