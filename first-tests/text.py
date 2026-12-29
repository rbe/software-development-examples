# Words from texts, so that the same word is always stored the same way.
import unicodedata


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def trim(part: str) -> str:
    # Cut both ends until a letter or a digit comes.
    # The first letter of a category: L letter, N number, M mark.
    start = 0
    while start < len(part) and unicodedata.category(part[start])[0] not in "LN":
        start += 1
    end = len(part)
    while end > start and unicodedata.category(part[end - 1])[0] not in "LNM":
        end -= 1
    return part[start:end]


def split(text: str) -> list[str]:
    words = []
    for part in normalize(text).split():
        word = trim(part)
        if word != "":
            words.append(word)
    return words
