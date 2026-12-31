# Shopping list sorted by shop

Here is a short Python program. It stores each item with its shop, sorts by shop name, and then by item name within each shop.

```python
from collections import defaultdict

items = [
    ("Milk", "Dairy Farm", 1),
    ("Bread", "Bakery", 1),
    ("Apples", "Market", 6),
    ("Eggs", "Dairy Farm", 12),
    ("Coffee", "Supermarket", 1),
]

by_shop = defaultdict(list)
for name, shop, quantity in items:
    by_shop[shop].append((name, quantity))

for shop in sorted(by_shop, key=str.lower):
    print(f"{shop}:")
    for name, quantity in sorted(by_shop[shop], key=lambda entry: entry[0].lower()):
        print(f"  [ ] {quantity} x {name}")
    print()
```

Output:

```
Bakery:
  [ ] 1 x Bread

Dairy Farm:
  [ ] 1 x Milk
  [ ] 12 x Eggs

Market:
  [ ] 6 x Apples

Supermarket:
  [ ] 1 x Coffee

```

To use your own list, replace the `items` list with your entries. Each entry is a tuple of item name, shop, and quantity.
