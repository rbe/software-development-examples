# Shows one note of another device and keeps a copy: python3 clients/peek.py NAME [SECONDS]
# A copy younger than SECONDS is shown without asking. If nobody answers, an old copy is better than none.
import json
import os
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

ADDRESS = os.environ.get("AIMEE_SYNC", "http://127.0.0.1:8070")
KEY = os.environ.get("AIMEE_SYNC_KEY", "")
COPIES = Path("copies")


def fetch(name: str) -> str:
    request = Request(f"{ADDRESS}/changes/{quote(name)}", headers={"Authorization": f"Bearer {KEY}"})
    with urlopen(request, timeout=3) as response:
        text = json.load(response).get("text", "(deleted)")
    return text.replace("\r\n", "\n")  # a note that was written on Windows


def show(name: str, longest: float) -> None:
    copy = COPIES / name
    age = time.time() - copy.stat().st_mtime if copy.exists() else None
    if age is not None and age < longest:
        print(copy.read_text(encoding="utf-8"), f"[copy, {age:.0f} s old]", sep="\n")
        return
    try:
        text = fetch(name)
    except HTTPError as error:
        sys.exit(f"The other device refuses, status {error.code}.")
    except OSError:
        if age is None:
            sys.exit("Nobody answers, and there is no copy.")
        print(copy.read_text(encoding="utf-8"), f"[nobody answers; copy, {age:.0f} s old]", sep="\n")
        return
    COPIES.mkdir(exist_ok=True)
    copy.write_text(text, encoding="utf-8")
    print(text, "[fresh]", sep="\n")


if __name__ == "__main__":
    note = Path(sys.argv[1]).name  # never a way out of the folder
    show(note, float(sys.argv[2]) if len(sys.argv) > 2 else 60)
