# A search tree: smaller values to the left of a node, larger ones to the right.
from random import Random
from time import perf_counter
from measure import milliseconds


def new_node(value):
    return {"value": value, "left": None, "right": None}


def side_for(node, value):
    if value < node["value"]:
        return "left"
    return "right"


def insert(node, value):
    while value != node["value"]:
        side = side_for(node, value)
        if node[side] is None:
            node[side] = new_node(value)
        node = node[side]


def contains(node, value):
    while node is not None:
        if value == node["value"]:
            return True
        node = node[side_for(node, value)]
    return False


def in_order(node):
    if node is None:
        return []
    return in_order(node["left"]) + [node["value"]] + in_order(node["right"])


def plant(values):
    tree = new_node(values[0])
    for value in values:
        insert(tree, value)
    return tree


def planted(names):
    # Says how long planting takes. The first half of the line appears at once, because of flush.
    print(f"planting {len(names)} names ...", end=" ", flush=True)
    start = perf_counter()
    tree = plant(names)
    print(f"{perf_counter() - start:.2f} s")
    return tree


def ask(tree, value):
    for _ in range(100):
        contains(tree, value)


if __name__ == "__main__":
    beds = ["hail", "dew", "rain", "beans", "frost", "peas", "snow"]
    tree = plant(beds)
    assert in_order(tree) == sorted(beds)
    print(in_order(tree))
    print("frost:", contains(tree, "frost"), "fog:", contains(tree, "fog"))

    names = [f"note-{number:04}" for number in range(10_000)]
    # The last name of all, asked 100 times
    print("sorted:  ", milliseconds(ask, planted(names), "note-9999"), "ms")
    Random(1).shuffle(names)
    print("shuffled:", milliseconds(ask, planted(names), "note-9999"), "ms")
