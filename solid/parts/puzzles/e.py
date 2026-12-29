def ticket(kind, price):
    tax = round(price * 0.07, 2)
    return f"{kind:<12}{price:>6.2f}\n{'tax':<12}{tax:>6.2f}"


print(ticket("bicycle", 3))
