"""Solution of part C: a text with only one kind of character needs a code too."""
from huffman import decode, encode, make_codes


def safe_codes(text):
    codes = make_codes(text)
    if len(codes) == 1:
        return {char: "0" for char in codes}
    return codes


if __name__ == "__main__":
    for text in ["aaaa", "banana bread"]:
        for make in [make_codes, safe_codes]:
            codes = make(text)
            print(make.__name__, repr(decode(encode(text, codes), codes)))
