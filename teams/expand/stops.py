from dataclasses import dataclass
from warnings import deprecated


@dataclass
class Stop:
    name: str
    east: int  # meters from the kitchen
    north: int


def distance_in_meters(a, b):
    # The bike follows the streets, so there is no shortcut.
    return abs(a.east - b.east) + abs(a.north - b.north)


@deprecated("use distance_in_meters")
def distance(a, b):
    # In kilometers.
    return distance_in_meters(a, b) / 1000


def find_stop(stops, name):
    for stop in stops:
        if stop.name == name:
            return stop
    return None
