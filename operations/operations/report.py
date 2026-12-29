"""Reads the newest copy and the looks of the alarm, and says how the last weeks went. python3 operations/report.py [COPY] [LOOKS]"""
# It asks the copy and not the live database, so it disturbs nobody. In it are only numbers per day, no questions.
import os
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import NamedTuple

# What the model costs for a million tokens. Look them up and write the date beside them.
READ = float(os.environ.get("AIMEE_PRICE_READ", "0"))
WRITTEN = float(os.environ.get("AIMEE_PRICE_WRITTEN", "0"))
MOST = float(os.environ.get("AIMEE_MONTH_LIMIT", "inf"))  # for a month, in the same currency


class Week(NamedTuple):
    first: date
    asked: int = 0
    answered: int = 0
    unknown: int = 0
    read: int = 0
    written: int = 0

    @property
    def lost(self) -> float:
        """The share of the questions with an end that got "I don't know"."""
        return self.unknown / max(1, self.answered + self.unknown)

    @property
    def cost(self) -> float:
        return (self.read * READ + self.written * WRITTEN) / 1_000_000


def weeks(copy: Path) -> list[Week]:
    """Add up the days of the table questions, from Monday to Sunday."""
    found: dict[date, Week] = {}
    with sqlite3.connect(f"file:{copy}?mode=ro", uri=True) as database:
        for day, *numbers in database.execute("SELECT day, asked, answered, unknown, read, written FROM questions ORDER BY day"):
            monday = date.fromisoformat(day) - timedelta(days=date.fromisoformat(day).weekday())
            old = found.get(monday, Week(monday))
            found[monday] = Week(monday, *(a + b for a, b in zip(old[1:], numbers, strict=True)))
    return [found[monday] for monday in sorted(found)]


def warnings(found: list[Week]) -> list[str]:
    """Compare the last full week with those before it. Few questions prove nothing."""
    texts = []
    if len(found) > 1:
        *before, last = found
        usual = Week(last.first, *(sum(numbers) for numbers in zip(*(week[1:] for week in before))))
        if last.answered + last.unknown >= 20 and last.lost > 2 * usual.lost:
            texts.append(f'"I don\'t know" in {last.lost:.0%} of the answers, before it was {usual.lost:.0%}')
        each, was = last.read / max(1, last.asked), usual.read / max(1, usual.asked)
        if last.asked >= 20 and each > 1.5 * was:
            texts.append(f"{each:.0f} tokens read for each question, before it was {was:.0f}")
    if found and found[-1].cost * 30 / 7 > MOST:
        texts.append(f"at this rate, a month costs {found[-1].cost * 30 / 7:.2f}")
    return texts


def availability(looks: Path, days: int = 30) -> str:
    since = datetime.now().astimezone() - timedelta(days=days)
    rows = [line.split("\t") for line in looks.read_text(encoding="utf-8").splitlines()]
    results = [what == "good" for when, what in rows if datetime.fromisoformat(when) > since]
    return f"{sum(results)} of {len(results)} looks were good: {sum(results) / max(1, len(results)):.2%}"


def main() -> None:
    copies = sorted(Path("backups").glob("aimee-*.db"))
    copy = Path(sys.argv[1]) if len(sys.argv) > 1 else copies[-1]
    looks = Path(sys.argv[2] if len(sys.argv) > 2 else "looks.tsv")
    if looks.exists():
        print(availability(looks))
    found = weeks(copy)
    print("week of     asked  don't know  read each    cost")
    for week in found[-5:]:
        print(f"{week.first}  {week.asked:5}  {week.lost:10.0%}  {week.read / max(1, week.asked):9.0f}  {week.cost:6.2f}")
    problems = warnings(found)
    for text in problems:
        print("Look at this:", text)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
