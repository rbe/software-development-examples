# Two repairs. First: a receipt says which text it is for.
# Second: the workshop never goes back to an older text.
from checker import report
from exchange import START, TEXTS, nothing_lost


def steps(state, keep_newer):
    written, outbox, workshop, line = state
    if written < TEXTS:
        yield f"train writes text {written + 1}", (written + 1, True, workshop, line)
    if outbox:
        yield f"train sends text {written}", (
            written, outbox, workshop, line | {("note", written)})
    for kind, number in sorted(line):
        if kind == "note":
            newest = max(workshop, number) if keep_newer else number
            yield f"workshop receives text {number}", (
                written, outbox, newest, line | {("receipt", number)})
        elif number == written:
            yield f"train receives receipt {number}", (written, False, workshop, line)


if __name__ == "__main__":
    report("receipt with a number", START, lambda s: steps(s, False), nothing_lost)
    report("and never an older text", START, lambda s: steps(s, True), nothing_lost)
