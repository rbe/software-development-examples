"""Hamming's code of 1950: three extra bits find and repair one wrong bit in seven."""


def protect(four):
    a, b, c, d = four
    return [a ^ b ^ d, a ^ c ^ d, a, b ^ c ^ d, b, c, d]


def wrong_place(seven):
    place = 0
    for number, bit in enumerate(seven, start=1):
        if bit == 1:
            place ^= number
    return place


def repair(seven):
    seven = list(seven)
    place = wrong_place(seven)
    if place > 0:
        seven[place - 1] ^= 1
    return [seven[2], seven[4], seven[5], seven[6]]


if __name__ == "__main__":
    sent = protect([1, 0, 1, 1])
    print("sent    ", sent, wrong_place(sent))
    received = list(sent)
    received[4] ^= 1
    print("received", received, wrong_place(received))
    print("repaired", repair(received))
    received[0] ^= 1
    print("two wrong", received, wrong_place(received), repair(received))
