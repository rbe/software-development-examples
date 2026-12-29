# Turns texts into vectors for aimeed. The model itself runs in llama-server.
# This service keeps no text and no vector. Its log has the number of each request, the path and the time.
import json
import math
import os
import sys
import time
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

from pieces import cut

MODEL = os.environ.get("AIMEE_MODEL", "http://127.0.0.1:8091")
PORT = int(os.environ.get("AIMEE_EMBED_PORT", "8060"))
LISTEN = os.environ.get("AIMEE_EMBED_LISTEN", "127.0.0.1")  # only this computer, or this container
MAX_BODY = 2_000_000  # bytes
AT_ONCE = 16  # texts in one request to the model

opener = build_opener(ProxyHandler({}))  # texts go to the model directly, never through a proxy


class Refused(Exception):
    """The model does not take this text."""


def unit(numbers: list[float]) -> list[float]:
    """Return the vector with the same direction and the length 1."""
    length = math.sqrt(sum(number * number for number in numbers))
    if length == 0:
        raise Refused
    return [number / length for number in numbers]


def vectors(texts: list[str]) -> list[list[float]]:
    found = []
    for start in range(0, len(texts), AT_ONCE):
        body = json.dumps({"input": texts[start:start + AT_ONCE]}).encode()
        request = Request(MODEL + "/v1/embeddings", body, {"Content-Type": "application/json"})
        try:
            with opener.open(request, timeout=50) as response:
                found += [unit(entry["embedding"]) for entry in json.load(response)["data"]]
        except HTTPError as error:
            if error.code == 503:  # the model is still being loaded
                raise
            raise Refused from error
    return found


def model() -> dict[str, Any]:
    with opener.open(MODEL + "/v1/models", timeout=5) as response:
        return {"model": json.load(response)["data"][0]["id"]}


def document(title: str, text: str) -> dict[str, Any]:
    places = cut(text)
    # Every piece gets the title, so that "it" and "there" have something to refer to.
    found = vectors([f"{title}\n{text[start:end]}" for start, end in places])
    return {"pieces": [{"start": start, "length": end - start, "vector": vector}
                       for (start, end), vector in zip(places, found, strict=True)]}


def question(text: str) -> dict[str, Any]:
    return {"vector": vectors([text])[0]}


class Handler(BaseHTTPRequestHandler):
    def parse_request(self) -> bool:
        self.start = time.monotonic()
        return super().parse_request()

    def do_GET(self) -> None:
        self.answer({"/model": model}.get(self.path), {})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        if length > MAX_BODY:
            self.send(413, {"error": "too large"})
            return
        try:
            data = json.loads(self.rfile.read(length))
        except ValueError:
            data = None
        self.answer({"/document": document, "/question": question}.get(self.path), data)

    def answer(self, function: Any, data: Any) -> None:
        if function is None:
            self.send(404, {"error": "not here"})
            return
        try:
            self.send(200, function(**data))
        except TypeError:
            self.send(400, {"error": "needed: JSON with title and text, or with text"})
        except Refused:
            self.send(422, {"error": "the model refuses this text"})
        except (OSError, HTTPException, ValueError, LookupError):
            self.send(502, {"error": "the model does not answer"})

    def send(self, status: int, data: dict[str, Any]) -> None:
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        # aimeed writes the same number into its own log.
        trace = self.headers.get("traceparent", "").split("-")[1:2]
        if trace and trace[0].isalnum():
            took = (time.monotonic() - self.start) * 1000
            print(f"{time.strftime('time=%Y-%m-%dT%H:%M:%S')} msg=embed path={self.path} status={status} ms={took:.0f} trace={trace[0][:8]}", flush=True)

    def log_message(self, *_: Any) -> None:
        pass


def main() -> None:
    server = ThreadingHTTPServer((LISTEN, PORT), Handler)
    print(f"Turning texts into vectors on http://{LISTEN}:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        sys.exit()


if __name__ == "__main__":
    main()
