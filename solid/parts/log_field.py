class Logged:
    """Notes with a log of every change. The dictionary is a part of it."""

    def __init__(self):
        self._notes = {}
        self.log = []

    def put(self, name, text):
        self.log.append(name)
        self._notes[name] = text

    def __len__(self):
        return len(self._notes)


notes = Logged()
notes.put("a.txt", "Ladder")
for name, text in {"b.txt": "Chairs", "c.txt": "Ferry"}.items():
    notes.put(name, text)
print(len(notes), "notes, in the log:", notes.log)
