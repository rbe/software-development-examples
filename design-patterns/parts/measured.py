import time


def measured(search):
    def wrapper(words):
        start = time.perf_counter()
        hits = search(words)
        print(f"{len(hits)} hits in {time.perf_counter() - start:.1f} s")
        return hits
    return wrapper


@measured
def slow_search(words):
    time.sleep(0.2)
    return ["2026-05-14-beer-garden.txt"]


print(slow_search("terrace"))
