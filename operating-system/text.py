# Words from texts, so that the same word is always stored the same way.
# The splitter in Rust does the work. Without it, the Python version does.
import unicodedata
from ctypes import CDLL, Structure, c_char_p, c_size_t, c_void_p, string_at
from pathlib import Path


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


def python_split(text: str) -> list[str]:
    words = []
    for part in normalize(text).split():
        word = trim(part)
        if word != "":
            words.append(word)
    return words


class Words(Structure):
    # Like the struct Words in splitter/src/lib.rs, field by field.
    _fields_ = [("start", c_void_p), ("length", c_size_t)]


def load() -> CDLL | None:
    try:
        library = CDLL(str(Path(__file__).parent / "bin" / "splitter.so"))
    except OSError:
        return None
    library.splitter_split.argtypes = [c_char_p, c_size_t]
    library.splitter_split.restype = Words
    library.splitter_free.argtypes = [Words]
    library.splitter_free.restype = None
    return library


LIBRARY = load()


def split(text: str) -> list[str]:
    if LIBRARY is None:
        return python_split(text)
    data = text.encode("utf-8", "surrogatepass")
    result = LIBRARY.splitter_split(data, len(data))
    if result.start is None:
        return python_split(text)
    # string_at makes a copy, so the memory in Rust can go back at once.
    words = string_at(result.start, result.length).decode("utf-8")
    LIBRARY.splitter_free(result)
    return words.split()
