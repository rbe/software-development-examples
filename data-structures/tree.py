# Walk through a folder and all folders in it, and count the files.
import sys
from pathlib import Path


def walk(folder, depth):
    files = 0
    for path in sorted(folder.iterdir()):
        if path.is_dir() and not path.is_symlink():
            print("    " * depth + path.name)
            files += walk(path, depth + 1)
        else:
            files += 1
    return files


if __name__ == "__main__":
    print("Files:", walk(Path(sys.argv[1]), 0))
