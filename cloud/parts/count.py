calls = 0


def handle(event: dict) -> dict:
    global calls
    calls += 1
    return {"calls": calls}
