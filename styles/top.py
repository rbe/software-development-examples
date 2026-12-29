# A side effect that nobody ordered.
def longest(names):
    names.sort(key=len, reverse=True)
    return names[0]


def longest_pure(names):
    return sorted(names, key=len, reverse=True)[0]


if __name__ == "__main__":
    for function in (longest, longest_pure):
        days = ["Monday", "Tuesday", "Wednesday"]
        print(function(days), days)
