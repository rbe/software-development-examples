class Ferry:
    def board(self, kind):
        """Return True if there is room, otherwise False."""
        return True


class NightFerry(Ferry):
    def board(self, kind):
        return kind != "car"


for ferry in (Ferry(), NightFerry()):
    print("Come in" if ferry.board("car") else "Please wait")
