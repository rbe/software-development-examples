# The same evaluation in Python, with tuples as nodes.
def matches(node, words):
    match node:
        case ("not", inner):
            return not matches(inner, words)
        case ("and", left, right):
            return matches(left, words) and matches(right, words)
        case word:
            return word in words


tree = ("and", "terrace", ("not", "winter"))
print(matches(tree, {"café", "roof", "terrace"}))
print(matches(tree, {"restaurant", "terrace", "winter"}))
print(matches(("or", "terrace", "garden"), {"terrace"}))
