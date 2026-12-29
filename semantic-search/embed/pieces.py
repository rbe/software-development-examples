# Cuts a long text into pieces, because one vector can stand for only one subject.
import re

SIZE = 400  # characters in a piece

# A sentence with the spaces after it. A line is a sentence too.
SENTENCE = re.compile(r".+?(?:[.!?:;]\s+|\n\s*|$)", re.DOTALL)


def cut(text: str, size: int = SIZE) -> list[tuple[int, int]]:
    """Return the start and the end of each piece. Neighbors share a sentence if there is room."""
    ends = [0]
    for sentence in SENTENCE.finditer(text):
        # A sentence without an end is cut hard.
        ends += range(sentence.start() + size, sentence.end(), size)
        ends.append(sentence.end())
    pieces = []
    first = 0
    for last in range(1, len(ends)):
        if last + 1 == len(ends) or ends[last + 1] - ends[first] > size:
            pieces.append((ends[first], ends[last]))
            # The next piece begins with the last sentence of this one.
            shared = last > first + 1 and last + 1 < len(ends) \
                and ends[last + 1] - ends[last - 1] <= size
            first = last - 1 if shared else last
    return pieces or [(0, len(text))]
