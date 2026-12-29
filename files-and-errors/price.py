import sys


def parse_price(text):
    # Raises ValueError if the text is not a whole number.
    return int(text)


def maybe_price(text):
    # The price, or None if the text is not a whole number.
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
