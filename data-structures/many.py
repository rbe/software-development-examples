# Makes a garden diary with as many notes as you like. Every run makes the same ones.
from datetime import date, timedelta
from random import Random

WORDS = """apples beans bees blossom bucket carrots cherries cold compost dew
dry fence fog frost grass hedge hoed ladder lettuce mild mowed onions peas
pears picked planted plums potatoes pruned rain roses rake slugs snow soil
sowed spade storm sun tomatoes tulips warm watered weeds wind""".split()


def make_notes(number):
    chance = Random(1)
    notes = {}
    for day in range(number):
        name = f"{date(1999, 5, 1) + timedelta(days=day)}-garden.txt"
        words = chance.choices(WORDS, k=200)
        # Hail fell on three days, all of them in the first summer.
        if day in (7, 42, 77):
            words.append("hail")
        notes[name] = "Garden\n\n" + " ".join(words) + ".\n"
    return notes
