def shipping(total, express):
    cost = 5
    if total > 50:
        cost = 0
    if express:
        cost = cost + 8
    return cost


print(shipping(50, False))
