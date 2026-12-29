class Ferry:
    def board(self, kind):
        """Return True if there is room, otherwise False."""
        return True


class NightFerry(Ferry):
    def board(self, kind):
        if kind == "car":
            raise RuntimeError("no cars at night")
        return True


for ferry in (Ferry(), NightFerry()):
    print("Come in" if ferry.board("car") else "Please wait")
