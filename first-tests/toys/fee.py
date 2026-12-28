# The late fee of the toy library in cents: 14 days are free, then 50 a day, at most 500.


def late_fee(days):
    if days <= 14:
        return 0
    return min((days - 14) * 50, 500)
