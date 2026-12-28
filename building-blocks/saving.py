# How many months until the telescope is paid for?
import sys

price = int(input("Price: "))
monthly = int(input("Saved per month: "))

# Without this check, the loop below may never end.
if monthly <= 0:
    sys.exit("That way it takes forever.")

months = 0
saved = 0
while saved < price:
    saved += monthly
    months += 1

print("Months:", months)
