# A small hash table: a list of eight buckets, and a function that picks one.
def number_of(key):
    total = 0
    for char in key:
        total += ord(char)
    return total


def put(buckets, key, value):
    bucket = buckets[number_of(key) % len(buckets)]
    for pair in bucket:
        if pair[0] == key:
            pair[1] = value
            return
    bucket.append([key, value])


def get(buckets, key):
    for pair in buckets[number_of(key) % len(buckets)]:
        if pair[0] == key:
            return pair[1]
    return None


if __name__ == "__main__":
    buckets = [[], [], [], [], [], [], [], []]
    for key, value in (("hail", 3), ("peas", 12), ("rain", 210), ("frost", 48), ("snow", 31), ("pears", 9), ("spare", 1)):
        put(buckets, key, value)
    for number, bucket in enumerate(buckets):
        print(number, bucket)
    print(get(buckets, "hail"), get(buckets, "storm"))
