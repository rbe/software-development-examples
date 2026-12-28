from math import log

from index import lookup
from model import Hit
from notes import title_of
from text import split


def rank(notes, index, words):
    names = lookup(index, words)
    if len(names) > 0:
        entries = []
        for name in names:
            found = split(notes[name])
            score = 0
            for word in words:
                count = 0
                for other in found:
                    if other == word:
                        count = count + 1
                rarity = log(len(notes) / len(index[word]))
                score = score + count / len(found) * rarity
            entries.append((-score, name, title_of(notes[name])))
        entries.sort()
        hits = []
        for entry in entries:
            hits.append(Hit(entry[1], -entry[0], entry[2]))
        return hits
    else:
        return []


def correct(index, words):
    corrected = []
    messages = []
    for word in words:
        if word not in index:
            close = []
            for known in index:
                if len(known) - len(word) <= 1 and len(word) - len(known) <= 1:
                    above = list(range(len(known) + 1))
                    for i in range(len(word)):
                        row = [i + 1]
                        for j in range(len(known)):
                            if word[i] == known[j]:
                                row.append(min(above[j], above[j + 1] + 1, row[j] + 1))
                            else:
                                row.append(min(above[j] + 1, above[j + 1] + 1, row[j] + 1))
                        above = row
                    if above[len(known)] == 1:
                        close.append(known)
            close.sort()
            if len(close) == 1:
                messages.append(f'No note has "{word}". Searching for "{close[0]}".')
                corrected.append(close[0])
            else:
                if len(close) > 1:
                    messages.append(f'No note has "{word}". Similar words: {", ".join(close)}')
                corrected.append(word)
        else:
            corrected.append(word)
    return corrected, messages
