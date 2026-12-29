# A generic function in Python: what goes in comes out. The last line is wrong on purpose.
def first[T](items: list[T]) -> T | None:
    if len(items) == 0:
        return None
    return items[0]


price = first([35, 240, 19])
if price is not None:
    print(price + 1)
    print(price.upper())
