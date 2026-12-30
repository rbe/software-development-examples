# Ask find for every coat, in rows of every small length.
from cloakroom import find

for length in range(1, 11):
    tags = list(range(length))
    missed = [tag for tag in tags if find(tags, tag) is None]
    print(f"{length:2} coats, not found: {missed}")
