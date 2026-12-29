"""halve.py FILE COMMAND...: the smallest part of FILE with which COMMAND still ends with exit code 1

COMMAND reads the part from the file small.log.
"""
import subprocess
import sys
from pathlib import Path


def fails(lines, command):
    Path("small.log").write_text("".join(lines), encoding="utf-8")
    return subprocess.run(command, capture_output=True).returncode == 1


def smallest(lines, command):
    size = len(lines) // 2
    while size > 0:
        for start in range(0, len(lines), size):
            rest = lines[:start] + lines[start + size:]
            if fails(rest, command):
                print(f"{len(rest)} lines are enough")
                lines = rest
                break
        else:
            size //= 2
        size = min(size, len(lines) // 2)
    return lines


if __name__ == "__main__":
    file, *command = sys.argv[1:]
    lines = Path(file).read_text(encoding="utf-8").splitlines(keepends=True)
    if not fails(lines, command):
        sys.exit("With the whole file, there is no fault.")
    lines = smallest(lines, command)
    fails(lines, command)
    print("".join(lines), end="")
