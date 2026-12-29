# Three ways to sort: by inserting, by merging, and the one that comes with Python.
from catalog import make_titles
from measure import milliseconds


def insertion_sort(values):
    done = []
    for value in values:
        place = len(done)
        while place > 0 and done[place - 1] > value:
            place -= 1
        done.insert(place, value)
    return done


def merge(left, right):
    result = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        if right[j] < left[i]:
            result.append(right[j])
            j += 1
        else:
            result.append(left[i])
            i += 1
    return result + left[i:] + right[j:]


def merge_sort(values):
    if len(values) <= 1:
        return values
    middle = len(values) // 2
    return merge(merge_sort(values[:middle]), merge_sort(values[middle:]))


if __name__ == "__main__":
    for number in (1000, 2000, 4000, 8000):
        titles = make_titles(number)
        assert insertion_sort(titles) == merge_sort(titles) == sorted(titles)
        print(number, "titles, in ms")
        for sort in (insertion_sort, merge_sort, sorted):
            print(f"  {sort.__name__:15}", milliseconds(sort, titles))
