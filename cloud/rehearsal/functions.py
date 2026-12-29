"""Plays a service that runs functions. POST /look starts function/look.py in a process of its own, and the log says
what the call would cost."""
import json
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "function"
MEMORY = 0.125  # GB. Real services charge the memory that you have ordered
LIMIT = 10  # seconds
START = "import importlib, json, sys; print(json.dumps(importlib.import_module(sys.argv[1]).handle(json.load(sys.stdin))))"


class Door(BaseHTTPRequestHandler):
    def do_POST(self):
        name = self.path.strip("/")
        event = self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 100_000)) or b"{}"
        if not name.isidentifier() or not (FOLDER / f"{name}.py").is_file():
            return self.answer(404, {"error": "no such function"})
        start = time.monotonic()
        try:
            process = subprocess.run([sys.executable, "-c", START, name], cwd=FOLDER, input=event, capture_output=True, timeout=LIMIT)
            status, result = (200, json.loads(process.stdout)) if process.returncode == 0 else (500, {"error": "the function failed"})
            sys.stderr.write(process.stderr.decode())
        except subprocess.TimeoutExpired:
            status, result = 504, {"error": f"stopped after {LIMIT} s"}
        took = time.monotonic() - start
        self.answer(status, result)
        print(f"{name}: status {status}, {took:.2f} s, {took * MEMORY:.4f} GB-seconds", flush=True)

    def answer(self, status, result):
        body = json.dumps(result).encode() + b"\n"
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 9000), Door).serve_forever()
