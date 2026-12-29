# Files the notes from a tray. One line only checks, or so it seems.

class Tray:
    def __init__(self, notes):
        self.notes = notes

    def next(self):
        return self.notes.pop(0)


tray = Tray(["Ladder", "Valve", "Hedge", "Bin day"])
while tray.notes:
    assert tray.next() != "", "a note is empty"
    print("Filed:", tray.next())
