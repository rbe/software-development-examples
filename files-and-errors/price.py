import sys


class PriceError(ValueError):
    pass


def parse_price(text):
    # Raises ValueError if the text is not a price in whole euros.
    price = int(text)
    if price < 0:
        raise PriceError(f"a price cannot be {price}")
    return price


def maybe_price(text):
    # The price, or None if the text is not a price.
    try:
        return parse_price(text)
    except ValueError:
        return None


for text in sys.argv[1:]:
    price = maybe_price(text)
    if price is None:
        print(f"Not a price: {text}", file=sys.stderr)
    else:
        print("Price:", price)
