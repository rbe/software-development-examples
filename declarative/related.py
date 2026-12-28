# Which notes belong together, step by step.
mentions = [
    ("heating", "valve"), ("heating", "cellar"), ("heating", "paint"),
    ("main_valve", "valve"), ("hall_paint", "paint"), ("hall_paint", "cellar"),
    ("winter_terrace", "terrace"), ("terrace_boards", "terrace"),
    ("roof_cafe", "terrace"), ("roof_cafe", "library"),
    ("library_card", "library"), ("flowers", "jana"), ("books", "jana"),
]


def related(mentions):
    notes_with = {}
    for note, topic in mentions:
        if topic not in notes_with:
            notes_with[topic] = []
        notes_with[topic].append(note)

    pairs = set()
    for notes in notes_with.values():
        for first in notes:
            for second in notes:
                if first < second:
                    pairs.add((first, second))
    return sorted(pairs)


for first, second in related(mentions):
    print(f"{first}|{second}")
