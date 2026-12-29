"""Plays your telephone: shows each message with the time at which it arrived. python3 operations/phone.py [PORT]"""
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any


class Phone(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        text = self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 4000)).decode(errors="replace")
        loud = "!!" if self.headers.get("Priority") == "urgent" else "  "
        print(f"{time.strftime('%H:%M:%S')} {loud} {self.headers.get('Title')}: {text}", flush=True)
        self.send_response(200)
        self.end_headers()

    def log_message(self, *_: Any) -> None:
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8070
    HTTPServer(("127.0.0.1", port), Phone).serve_forever()
