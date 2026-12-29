"""python3 upcoming.py: a missing date is dealt with in one place."""
from datetime import date

from notes import date_of


def days_left(day: date, today: date) -> int:
    return (day - today).days


def upcoming(notes: list[str], today: date) -> list[str]:
    lines = []
    for note in notes:
        day = date_of(note)
        if day is not None and day >= today:
            lines.append(f"in {days_left(day, today)} days: {note[11:]}")
    return lines


if __name__ == "__main__":
    notes = ["2026-05-14 Beer garden", "Bins", "2026-06-12 Birthday"]
    for line in upcoming(notes, date(2026, 6, 1)):
        print(line)
    for line in upcoming([], date(2026, 6, 1)):
        print(line)
