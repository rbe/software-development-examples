# Shopping list sorted by shop, with design patterns

Here is a small Python program. It uses three patterns:

- **Strategy**: the way items are grouped and sorted is a replaceable object, so you can later sort by aisle or price without touching the printer.
- **Builder-style list object**: `ShoppingList` collects items and exposes one clear method to add them.
- **Template-free printing**: the printer only formats output, so the display can change without touching the data.

```python
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable, Protocol


@dataclass(frozen=True)
class Item:
    name: str
    shop: str
    quantity: int = 1


class SortStrategy(Protocol):
    """Strategy: decides how a list of items is grouped and ordered."""

    def group(self, items: Iterable[Item]) -> dict[str, list[Item]]:
        ...


class ByShop:
    def group(self, items: Iterable[Item]) -> dict[str, list[Item]]:
        groups: dict[str, list[Item]] = defaultdict(list)
        for item in items:
            groups[item.shop].append(item)
        # Shops in alphabetical order, items inside each shop in alphabetical order.
        return {
            shop: sorted(groups[shop], key=lambda i: i.name.lower())
            for shop in sorted(groups, key=str.lower)
        }


class ShoppingList:
    def __init__(self) -> None:
        self._items: list[Item] = []

    def add(self, name: str, shop: str, quantity: int = 1) -> "ShoppingList":
        self._items.append(Item(name, shop, quantity))
        return self  # allows chaining

    @property
    def items(self) -> tuple[Item, ...]:
        return tuple(self._items)


class ListPrinter:
    def __init__(self, strategy: SortStrategy) -> None:
        self._strategy = strategy

    def render(self, shopping_list: ShoppingList) -> str:
        lines: list[str] = []
        for shop, items in self._strategy.group(shopping_list.items).items():
            lines.append(f"{shop}:")
            for item in items:
                lines.append(f"  [ ] {item.quantity} x {item.name}")
            lines.append("")
        return "\n".join(lines).rstrip()


def main() -> None:
    shopping_list = (
        ShoppingList()
        .add("Milk", "Dairy Farm")
        .add("Bread", "Bakery")
        .add("Apples", "Market", 6)
        .add("Eggs", "Dairy Farm", 12)
        .add("Coffee", "Supermarket")
    )
    print(ListPrinter(ByShop()).render(shopping_list))


if __name__ == "__main__":
    main()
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

Why these patterns: the program is short, so a single function would do. The patterns pay off only if you expect the sorting rule or the output format to change. If you need neither, the simpler version without the `SortStrategy` protocol is fine.
