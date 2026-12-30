# Exercise, part B: the workshop keeps a text in memory first and saves it later.
# When the power fails, only the disk is left. A state has one more place: disk.
from checker import report

TEXTS = 2
START = (0, False, 0, 0, frozenset())


def steps(state, careful):
    written, outbox, memory, disk, line = state
    if written < TEXTS:
        yield f"train writes text {written + 1}", (written + 1, True, memory, disk, line)
    if outbox:
        yield f"train sends text {written}", (
            written, outbox, memory, disk, line | {("note", written)})
    for kind, number in sorted(line):
        if kind == "note" and careful:
            newest = max(memory, number)
            yield f"workshop receives text {number}", (written, outbox, newest, disk, line)
        elif kind == "note":
            newest = max(memory, number)
            yield f"workshop receives text {number}", (
                written, outbox, newest, disk, line | {("receipt", number)})
        elif number == written:
            yield f"train receives receipt {number}", (written, False, memory, disk, line)
    after = line | {("receipt", memory)} if careful and memory else line
    yield "workshop saves", (written, outbox, memory, memory, after)
    yield "the power fails", (written, outbox, disk, disk, line)


def nothing_lost(state):
    written, outbox, memory, disk, _ = state
    return outbox or memory == written


if __name__ == "__main__":
    report("receipt before saving", START, lambda s: steps(s, False), nothing_lost)
    report("receipt after saving", START, lambda s: steps(s, True), nothing_lost)
