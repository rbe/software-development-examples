# Encrypts a copy of the database, and opens it again.
import sys
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

USAGE = "Usage: backup.py new KEY | lock FILE KEY | open FILE.locked KEY"


def write_private(path: Path, content: bytes) -> None:
    """Writes a new file that only this account can read."""
    path.touch(mode=0o600, exist_ok=False)
    path.write_bytes(content)


def main() -> None:
    match sys.argv[1:]:
        case ["new", key]:
            write_private(Path(key), Fernet.generate_key())
        case ["lock", name, key]:
            box = Fernet(Path(key).read_bytes())
            write_private(Path(name + ".locked"), box.encrypt(Path(name).read_bytes()))
        case ["open", name, key]:
            box = Fernet(Path(key).read_bytes())
            try:
                content = box.decrypt(Path(name).read_bytes())
            except InvalidToken:
                sys.exit(f"{name}: wrong key, or changed")
            write_private(Path(name.removesuffix(".locked") + ".opened"), content)
        case _:
            sys.exit(USAGE)


if __name__ == "__main__":
    main()
