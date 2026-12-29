# Ask for a price until the answer is a whole number.
import sys


def ask_price():
    while True:
        answer = input("Price in euros: ")
        try:
            return int(answer)
        except ValueError:
            print("Please type a whole number, such as 240.")


try:
    price = ask_price()
except EOFError:
    sys.exit("\nNo price, nothing to calculate.")
print("Price:", price)
