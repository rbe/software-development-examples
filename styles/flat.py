# Five short programs about the bills of a shared flat. Which style is which?
BILLS = [("Ada", 30), ("Ben", 12), ("Ada", 8), ("Cem", 25)]

print("Program 1")
total = 0
for name, amount in BILLS:
    total += amount
print(total)

print("Program 2")
class Purse:
    def __init__(self):
        self._amount = 0

    def pay_in(self, amount):
        self._amount += amount

    def report(self):
        return f"{self._amount} in the purse"

purse = Purse()
purse.pay_in(30)
purse.pay_in(12)
print(purse.report())

print("Program 3")
print(sum(map(lambda bill: bill[1], filter(lambda bill: bill[0] == "Ada", BILLS))))

print("Program 4")
def add_bill(sums, name, amount):
    if name not in sums:
        sums[name] = 0
    sums[name] += amount

def add_all(sums, bills):
    for name, amount in bills:
        add_bill(sums, name, amount)

sums = {}
add_all(sums, BILLS)
print(sums)

print("Program 5")
print(", ".join(sorted({name for name, amount in BILLS})).upper())
