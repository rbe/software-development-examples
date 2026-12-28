# A box is a list. What lies in it is a thing or another box.
attic = ["skis", ["cups", "plates", ["spoons"]], "tent"]


def count_things(box):
    things = 0
    for item in box:
        if isinstance(item, list):
            things += count_things(item)
        else:
            things += 1
    return things


print(count_things(attic))
