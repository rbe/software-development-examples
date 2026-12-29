# Search with and without the index, at three sizes.
from index import build, lookup
from many import make_notes
from measure import milliseconds
from slow import find

for number in (100, 1000, 10_000):
    notes = make_notes(number)
    index = build(notes)
    # Both ways must find the same notes, or the times mean nothing.
    assert set(find(notes, "hail")) == lookup(index, ["hail"])
    print(number, "notes, in ms")
    print("  find  ", milliseconds(find, notes, "hail"))
    print("  build ", milliseconds(build, notes))
    print("  lookup", milliseconds(lookup, index, ["hail"]))
