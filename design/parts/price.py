# A ticket price. How it is stored is nobody's business outside of this class.

class Price:
    def __init__(self, text):
        euros, _, cents = text.partition(".")
        self._cents = int(euros) * 100 + int(cents.ljust(2, "0"))

    def times(self, number):
        total = self._cents * number
        return f"{total // 100}.{total % 100:02}"


ticket = Price("8.50")
print("Three tickets:", ticket.times(3))

ticket._cents = 8  # somebody outside remembers whole euros
print("Three tickets:", ticket.times(3))
