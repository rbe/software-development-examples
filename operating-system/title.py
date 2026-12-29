# Print the first line of every file that is named on the command line.
import sys


def title(path):
    with open(path, encoding="utf-8") as file:
        return file.readline().strip()


for path in sys.argv[1:]:
    try:
        print(title(path))
    except (OSError, UnicodeDecodeError) as error:
        print(f"Skipped: {path}: {error}", file=sys.stderr)
