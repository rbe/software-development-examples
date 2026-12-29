# Faulty on purpose: gives the same memory back twice.
from text import LIBRARY

assert LIBRARY is not None, "run make first"
data = b"The bike lock is in the shed"
result = LIBRARY.splitter_split(data, len(data))
LIBRARY.splitter_free(result)
LIBRARY.splitter_free(result)
print("Everything is fine.")
