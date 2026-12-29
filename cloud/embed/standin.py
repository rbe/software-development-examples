# Takes the place of llama-server in the tests. It knows three subjects and nothing else.
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

SUBJECTS = [
    ("terrace", "terrasse", "outside", "garden", "chestnut", "river", "water", "café"),
    ("key", "schlüssel", "door", "neighbors"),
    ("pumpkin", "soup", "ginger", "suppe"),
]


def embedding(text: str) -> list[float]:
    # The last number keeps a text without any subject from being only zeros.
    words = re.findall(r"\w+", text.casefold())
    return [float(sum(words.count(word) for word in subject)) for subject in SUBJECTS] + [0.1]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send(200, {"data": [{"id": "stand-in"}]})

    def do_POST(self) -> None:
        texts = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["input"]
        if any(len(text) > 700 for text in texts):  # like a real model, it has a limit
            self.send(500, {"error": "input is too large to process"})
            return
        self.send(200, {"data": [{"embedding": embedding(text)} for text in texts]})

    def send(self, status: int, data: dict[str, Any]) -> None:
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_: Any) -> None:
        pass


def serve(port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    server = serve(int(sys.argv[1]) if len(sys.argv) > 1 else 8091)
    print(f"Stand-in for a model on http://127.0.0.1:{server.server_port}", flush=True)
    server.serve_forever()
