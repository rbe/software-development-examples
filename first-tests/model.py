# The types of Aimee: what a note, a document and a hit are.
import datetime
from dataclasses import dataclass


@dataclass(frozen=True)
class Note:
    name: str
    date: datetime.date
    title: str
    text: str


@dataclass(frozen=True)
class Document:
    name: str
    title: str
    text: str


@dataclass(frozen=True)
class Hit:
    source: str
    score: float
    excerpt: str

    def __post_init__(self) -> None:
        if self.source.strip() == "":
            raise ValueError("a hit needs a source")
