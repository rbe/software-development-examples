# Invents the catalog of a choir with as many titles as you like. Every run makes the same one.
from random import Random

KINDS = ["Ave Maria", "Carol", "Evening song", "Hymn", "Lullaby", "Madrigal", "Psalm", "Spring song"]


def make_titles(number):
    chance = Random(1)
    titles = [f"{chance.choice(KINDS)} no. {place}" for place in range(number)]
    # Three titles were bought twice.
    titles[-3:] = titles[:3]
    chance.shuffle(titles)
    return titles
