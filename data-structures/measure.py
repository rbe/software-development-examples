# How long does a function take? The middle one of five runs, in milliseconds.
from time import perf_counter


def milliseconds(function, *inputs):
    times = []
    for _ in range(5):
        start = perf_counter()
        function(*inputs)
        times.append((perf_counter() - start) * 1000)
    return f"{sorted(times)[2]:.4f}"
