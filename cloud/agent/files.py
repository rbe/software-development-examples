# Tools for one folder. Every path that the model names is checked here.
from pathlib import Path

from agent import Tool

LONGEST = 12_000  # characters of a result, so that one file cannot fill the context


class Folder:
    def __init__(self, folder: str):
        self.root = Path(folder).resolve(strict=True)

    def inside(self, name: str) -> Path:
        path = (self.root / name).resolve()  # follows links and ..
        if not path.is_relative_to(self.root):
            raise ValueError(f"{name} is outside of your folder")
        return path

    def list_files(self) -> str:
        names = (path.relative_to(self.root).as_posix() for path in self.root.rglob("*") if path.is_file())
        return "\n".join(sorted(name for name in names if not name.startswith((".", "bin/"))))

    def read_file(self, name: str) -> str:
        return self.inside(name).read_text(encoding="utf-8")[:LONGEST]

    def tools(self) -> list[Tool]:
        return [
            Tool("list_files", "Names of all files", self.list_files),
            Tool("read_file", "Returns the text of a file", self.read_file, {"name": "name of the file"}),
        ]
