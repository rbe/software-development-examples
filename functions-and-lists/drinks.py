def count(names):
    counts = {}
    for name in names:
        counts[name] = counts.get(name, 0) + 1
    return counts


orders = ["tea", "coffee", "tea", "tea"]
counts = count(orders)
for name in ["tea", "coffee", "juice"]:
    print(name, counts.get(name, 0))
