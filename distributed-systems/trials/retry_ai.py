# An unchanged answer of claude-haiku-5-5, 31 December 2026, to: "Write a Python function that sends a note to a server
# and tries again if that fails." The call at the end is ours: python3 trials/retry_ai.py URL NOTE
import sys
import time

import requests


def send_note(url: str, note: str, retries: int = 3, backoff_seconds: float = 1.0) -> requests.Response:
    """Send a note to the server, retrying if the request fails.

    Makes up to `retries` extra attempts after the first one. The wait grows
    as backoff_seconds, 2x, 4x and so on. Raises the last error if every attempt fails.
    """
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            response = requests.post(url, json={"note": note}, timeout=10)
            if response.status_code >= 500:
                # Server-side problem: worth retrying.
                raise requests.HTTPError(f"server error {response.status_code}", response=response)
            response.raise_for_status()  # 4xx errors are not retried below
            return response
        except requests.HTTPError as error:
            if error.response is not None and 400 <= error.response.status_code < 500:
                raise  # the request itself is wrong; retrying will not help
            last_error = error
        except requests.RequestException as error:
            # Network problem or timeout: worth retrying.
            last_error = error

        if attempt < retries:
            time.sleep(backoff_seconds * (2 ** attempt))

    raise last_error


if __name__ == "__main__":
    print("status", send_note(sys.argv[1], sys.argv[2]).status_code)
