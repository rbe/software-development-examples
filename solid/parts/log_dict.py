class Logged(dict):
    """A dictionary that writes down every change."""

    def __init__(self):
        super().__init__()
        self.log = []

    def __setitem__(self, name, text):
        self.log.append(name)
        super().__setitem__(name, text)


notes = Logged()
notes["a.txt"] = "Ladder"
notes.update({"b.txt": "Chairs", "c.txt": "Ferry"})
print(len(notes), "notes, in the log:", notes.log)
