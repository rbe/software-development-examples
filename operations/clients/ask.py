# Asks aimeed over the network: python3 clients/ask.py terrace not winter
# AIMEE_SESSION is the value of the cookie "session" from a login.
import json
import os
import sys
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SERVICE = os.environ.get("AIMEE_SERVICE", "http://127.0.0.1:8080")
SESSION = os.environ.get("AIMEE_SESSION", "")


def search(query: str) -> list[str]:
    address = f"{SERVICE}/search?{urlencode({'q': query})}"
    request = Request(address, headers={"Cookie": f"session={SESSION}"})
    with urlopen(request, timeout=3) as response:
        hits = json.load(response)["hits"]
    return [f"{hit['title']}: {hit['excerpt']}" for hit in hits]


def main() -> None:
    try:
        lines = search(" ".join(sys.argv[1:]))
    except HTTPError as error:
        sys.exit(f"Aimee refuses, status {error.code}: {error.read().decode()}")
    except TimeoutError:
        sys.exit("No complete answer within 3 seconds.")
    except (OSError, HTTPException) as error:
        sys.exit(f"The connection failed: {error}")
    except (ValueError, KeyError) as error:
        sys.exit(f"I do not understand the answer: {error!r}")
    print("\n".join(lines) or "Nothing found.")


if __name__ == "__main__":
    main()
