# The late fee of the toy library in cents, as an AI wrote it. It has a fault on purpose.


def late_fee(days):
    if days < 14:
        return 0
    return min((days - 13) * 50, 500)
