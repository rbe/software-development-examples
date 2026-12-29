# Lets an agent do one task in a copy of the repository: python3 agent/build.py FOLDER TASK FILE...
# It may write only the named files.
import sys
import time
from pathlib import Path

from agent import Tool, run
from fence import run_fenced
from files import LONGEST, Folder


class Workshop(Folder):
    """A folder in which an agent may write some files and run the tests."""

    def __init__(self, folder: str, writable: list[str]):
        super().__init__(folder)
        self.writable = {self.inside(name) for name in writable}

    def write_file(self, name: str, text: str) -> str:
        path = self.inside(name)
        if path not in self.writable:
            raise ValueError(f"you may not write {name}, only {sorted(path.name for path in self.writable)}")
        path.write_text(text, encoding="utf-8")
        return f"wrote {len(text.splitlines())} lines"

    def run_tests(self) -> str:
        return run_fenced(self.root, ["go", "test", "-vet=all", "./remind"])[:LONGEST]

    def tools(self) -> list[Tool]:
        return [
            *super().tools(),
            Tool("write_file", "Writes a complete file and replaces the old one", self.write_file,
                 {"name": "name of the file", "text": "the complete new content"}),
            Tool("run_tests", "Runs the tests and returns their output", self.run_tests),
        ]


def main() -> None:
    folder, task, *writable = sys.argv[1:]
    rules = (Path(folder) / "AGENTS.md").read_text(encoding="utf-8")
    start = time.monotonic()
    print(run(f"Do the task in {task}.", rules, Workshop(folder, writable).tools(), steps=15))
    print(f"After {time.monotonic() - start:.0f} seconds.")


if __name__ == "__main__":
    main()
