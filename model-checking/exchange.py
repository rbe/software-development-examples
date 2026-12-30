# The train sends its note to the workshop until the workshop has confirmed it.
# A state is a tuple: written, outbox, workshop, line.
#   written    number of the newest text on the train
#   outbox     True: the train still has something to deliver
#   workshop   number of the text that the workshop has
#   line       every message ever sent, notes and receipts
START = (0, False, 0, frozenset())
TEXTS = 2


def steps(state):
    """Yield every step that is possible now: its name and the state after it."""
    written, outbox, workshop, line = state
    if written < TEXTS:
        yield f"train writes text {written + 1}", (written + 1, True, workshop, line)
    if outbox:
        yield f"train sends text {written}", (
            written, outbox, workshop, line | {("note", written)})
    for kind, number in sorted(line):
        if kind == "note":
            yield f"workshop receives text {number}", (
                written, outbox, number, line | {("receipt", 0)})
        else:
            yield "train receives a receipt", (written, False, workshop, line)


def nothing_lost(state):
    """An empty outbox means that the workshop has the newest text."""
    written, outbox, workshop, _ = state
    return outbox or workshop == written
