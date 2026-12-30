# A train that never sends anything loses nothing. So ask for the end, too.
from checker import report
from exchange import START, nothing_lost
from numbered import steps as good_steps


def lazy_steps(state):
    for name, after in good_steps(state, keep_newer=True):
        if "sends" not in name:
            yield name, after


def delivered(state):
    written, outbox, workshop, _ = state
    return workshop == written and not outbox


def all_steps(state):
    return good_steps(state, keep_newer=True)


if __name__ == "__main__":
    report("lazy, nothing lost", START, lazy_steps, nothing_lost)
    report("lazy, delivered in the end", START, lazy_steps, nothing_lost, delivered)
    report("not lazy, delivered in the end", START, all_steps, nothing_lost, delivered)
