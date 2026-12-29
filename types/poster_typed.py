# The poster with type hints. The call at the end is wrong on purpose.
from datetime import date


def poster(title: str, day: date) -> None:
    print("When:", day)
    print(title.upper())


poster(date(2026, 7, 18), "Summer party")
