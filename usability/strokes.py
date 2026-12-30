"""Estimate how long a practiced person needs for a task, step by step (keystroke-level model)."""

SECONDS = {
    "K": 0.28,  # press a key
    "P": 1.1,   # point at something with the mouse
    "C": 0.2,   # click: press the button and let it go
    "H": 0.4,   # move the hand between keyboard and mouse
    "M": 1.2,   # think: decide, remember, look for something
}


def seconds(steps):
    total = 0
    for step in steps.split():
        count = int(step[1:] or 1)
        total += count * SECONDS[step[0]]
    return total


if __name__ == "__main__":
    for name, steps in [
        ("click into the field, type, click the button", "M H P C H M K7 M H P C"),
        ("click into the field, type, press Enter", "M H P C H M K7 M K"),
        ("the cursor is in the field already, press Enter", "M K7 M K"),
    ]:
        print(f"{seconds(steps):5.2f} s  {name}")
