class Office:
    def next_ferry(self): return "14:30"
    def sell(self, kind): return "ticket"
    def cancel_day(self): return "all ferries cancelled"


def sign_at_the_pier(office):
    return "Next ferry: " + office.next_ferry()


print(sign_at_the_pier(Office()))
