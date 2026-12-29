# Runs each candidate many times, in turn, and prints the fastest, the middle and the slowest run.
import shlex
import subprocess
import sys
from collections.abc import Callable
from time import perf_counter


def compare(candidates: dict[str, Callable[[], object]], rounds: int = 21) -> None:
    times: dict[str, list[float]] = {name: [] for name in candidates}
    for _ in range(rounds):
        for name, function in candidates.items():
            start = perf_counter()
            function()
            times[name].append((perf_counter() - start) * 1000)
    print(" fastest   middle  slowest  (milliseconds)")
    for name, values in times.items():
        values.sort()
        print(f"{values[0]:8.1f} {values[rounds // 2]:8.1f} {values[-1]:8.1f}  {name}")


def command(line: str) -> Callable[[], object]:
    # check=True stops the comparison if the command fails: a crash is very fast.
    return lambda: subprocess.run(shlex.split(line), check=True, capture_output=True)


if __name__ == "__main__":
    compare({f"{number} {line}": command(line) for number, line in enumerate(sys.argv[1:], start=1)})
