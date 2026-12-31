# The smallest server that keeps notes: python3 trials/inbox.py PORT. Every POST is kept and counted.
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

kept = []


class Inbox(BaseHTTPRequestHandler):
    def do_POST(self):
        kept.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))["note"])
        print(f"{len(kept)} kept: {kept}", flush=True)
        self.send_response(201)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *_):
        pass


HTTPServer(("127.0.0.1", int(sys.argv[1])), Inbox).serve_forever()
