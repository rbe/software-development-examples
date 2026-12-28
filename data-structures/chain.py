# A linked list: every node is a pair of a value and the next node.
def show(node):
    while node is not None:
        value, node = node
        print(value)


beds = ("beans", ("peas", ("roses", None)))
more = ("tulips", beds)
show(more)
print(more[1] is beds)
