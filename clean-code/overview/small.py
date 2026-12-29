# overview() in small functions with telling names: after the ideas of "Clean Code".
from collections import Counter

NO_DATE = "no date"


def overview(names):
    counts = Counter(month_of(name) for name in names)
    most = highest_count(counts)
    return [line_for(month, counts[month], most) for month in sorted(counts)]


def month_of(name):
    return name[:7] if starts_with_month(name) else NO_DATE


def starts_with_month(name):
    year, month = name[:4], name[5:7]
    return year.isdigit() and month.isdigit() and name[4] == "-" and name[7:8] == "-"


def highest_count(counts):
    return max([counts[month] for month in counts if month != NO_DATE], default=0)


def line_for(month, count, most):
    star = " *" if is_busiest(month, count, most) else ""
    return f"{month}: {count}{star}"


def is_busiest(month, count, most):
    return month != NO_DATE and count == most
