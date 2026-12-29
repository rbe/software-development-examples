# Three protections for text from outside, each one a pure function.
from html import escape


def is_word(text):
    # Validate: is this what we asked for? Yes or no.
    return text.isalpha() and len(text) <= 40


def encode(text):
    # Encode: the same text, written so that a browser shows it and does not obey it.
    return escape(text)


def sanitize(text):
    # Sanitize: keep what is allowed, drop the rest.
    return "".join([char for char in text if char.isalnum() or char == " "])


if __name__ == "__main__":
    text = "Bins <b>today</b>"
    print(is_word("bins"), is_word(text))
    print(encode(text))
    print(sanitize(text))
