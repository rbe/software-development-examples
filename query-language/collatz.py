# Halve an even number, else take three times the number plus one. Does it always reach 1?
import sys

number = int(sys.argv[1])
steps = 0
while number != 1:
    if number % 2 == 0:
        number = number // 2
    else:
        number = 3 * number + 1
    steps += 1
print("Reached 1 after", steps, "steps")
