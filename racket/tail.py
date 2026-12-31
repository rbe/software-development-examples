def down(n):
    if n == 0:
        return "done"
    return down(n - 1)


print(down(1_000_000))
