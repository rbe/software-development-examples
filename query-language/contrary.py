# Whatever halts() says about contrary(), it is wrong.
def halts(program):
    return False


def contrary():
    if halts(contrary):
        while True:
            pass


print("Will it stop?", halts(contrary))
contrary()
print("It has stopped.")
