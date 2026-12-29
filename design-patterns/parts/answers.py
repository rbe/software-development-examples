from functools import cache

notes = {"ladder.txt": "The ladder is in the shed."}
calls = 0


def ask_service(question):
    """Stands in for an AI service that charges for each answer."""
    global calls
    calls += 1
    return notes["ladder.txt"]


@cache
def ask(question):
    return ask_service(question)


print(ask("Where is the ladder?"))
print(ask("Where is the ladder?"))
notes["ladder.txt"] = "Somebody has borrowed the ladder."
print(ask("Where is the ladder?"))
print("paid for:", calls)
