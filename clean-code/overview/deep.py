# overview() in one piece, with comments: after the ideas of John Ousterhout.
import re
from collections import Counter

NO_DATE = "no date"


def overview(names):
    """Return one line for each month with its number of notes: "2026-05: 6".

    The names must begin with a date such as 2026-05-14. All others are counted
    together in a last line "no date". The busiest month gets a star at the end,
    and if several months share the first place, each of them gets one.
    """
    counts = Counter()
    for name in names:
        date = re.match(r"\d{4}-\d{2}-", name)
        counts[name[:7] if date else NO_DATE] += 1

    # "no date" is no month, so it never gets the star, however many there are.
    most = max([counts[month] for month in counts if month != NO_DATE], default=0)

    lines = []
    # Digits sort before letters, which puts "no date" at the end.
    for month in sorted(counts):
        star = " *" if month != NO_DATE and counts[month] == most else ""
        lines.append(f"{month}: {counts[month]}{star}")
    return lines
