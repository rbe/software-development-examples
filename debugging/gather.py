# Faulty on purpose: the second search knows something about the first.
notes = {"winter.txt": "terrace in winter", "boards.txt": "oil the terrace", "pool.txt": "opens at seven"}


def gather(word, found=[]):
    matching = [name for name, text in notes.items() if word in text.split()]
    found.extend(matching)
    return found


print(gather("terrace"))
print(gather("seven"))
