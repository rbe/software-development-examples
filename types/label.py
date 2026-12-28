# A protocol: everything that has a title of type str fits. The last line is wrong on purpose.
from typing import Protocol

from model import Document


class Titled(Protocol):
    @property
    def title(self) -> str: ...


def print_label(item: Titled) -> None:
    print("[", item.title, "]")


print_label(Document("lease.txt", "Lease", "Lease\n\nTwo months' notice."))
print_label("Lease")
