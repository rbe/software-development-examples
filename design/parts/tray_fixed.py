# Files the notes from a tray. Looking and taking away are two methods.

class Tray:
    def __init__(self, notes):
        self.notes = notes

    def first(self):
        return self.notes[0]

    def drop_first(self):
        del self.notes[0]


tray = Tray(["Ladder", "Valve", "Hedge", "Bin day"])
while tray.notes:
    assert tray.first() != "", "a note is empty"
    print("Filed:", tray.first())
    tray.drop_first()
