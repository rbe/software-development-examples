"""The register of a campsite answers questions and hands out no guests."""
import secrets
from datetime import date


class Register:
    def __init__(self):
        self.guests = []  # name, first day, last day
        self.ids = {}     # (purpose, id) -> place in the list

    def add(self, name, first, last):
        self.guests.append((name, first, last))
        given = {}
        for purpose in ("gate", "bar"):
            given[purpose] = secrets.token_hex(4)
            self.ids[purpose, given[purpose]] = len(self.guests) - 1
        return given

    def is_here(self, purpose, guest_id, day):
        place = self.ids.get((purpose, guest_id))
        if place is None:
            return False
        _, first, last = self.guests[place]
        return first <= day <= last


def join(one, other):
    return {key: (one[key], other[key]) for key in one.keys() & other.keys()}


register = Register()
runa = register.add("Runa", date(2026, 7, 3), date(2026, 7, 17))
today = date(2026, 7, 10)
print("may pay later:", register.is_here("bar", runa["bar"], today))
print("the bar with the number of the gate:", register.is_here("bar", runa["gate"], today))
print("one number:", join({17: "back at 03:40"}, {17: "eleven beers"}))
print("one number for each purpose:", join({runa["gate"]: "back at 03:40"}, {runa["bar"]: "eleven beers"}))
