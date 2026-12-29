# One message, two answers: who is asked decides what happens.
from objects import Archive, Document, Entry

archive = Archive()
archive.add(Entry("note.txt", "Rent: the rent rises in May."))
archive.add(Document("lease.txt", "Rent. The rent is due monthly. Late rent costs extra. Rent, rent, rent."))
print(archive.search(["rent"]))
