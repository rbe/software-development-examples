def price(kind):
    match kind:
        case "car":
            return 12
        case "bicycle":
            return 3
    return 2


print(price("bicycle"))
