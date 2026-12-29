# A bad line between two programs: python3 trials/line.py PORT ADDRESS request|answer|twice [HOW OFTEN]
# It passes requests from PORT on to ADDRESS. The first changes that come by get the fault, then the line is good.
import sys
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT, ADDRESS, FAULT = int(sys.argv[1]), sys.argv[2], sys.argv[3]
left = int(sys.argv[4]) if len(sys.argv) > 4 else 1


class Line(BaseHTTPRequestHandler):
    def pass_on(self):
        global left
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        fault = ""
        if self.command in ("PUT", "POST") and left > 0:
            left -= 1
            fault = FAULT
            print("Fault:", fault, flush=True)
        if fault == "request":
            return  # nothing is passed on, and the connection closes
        for _ in range(2 if fault == "twice" else 1):
            other = HTTPConnection(ADDRESS, timeout=10)
            other.request(self.command, self.path, body, dict(self.headers))
            answer = other.getresponse()
            content = answer.read()
            other.close()
        if fault == "answer":
            return  # the other side has done its work, and nobody hears of it
        self.send_response(answer.status)
        self.send_header("Content-Type", answer.headers.get("Content-Type", "text/plain"))
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    do_GET = do_PUT = do_POST = pass_on

    def log_message(self, *_):
        pass


HTTPServer(("127.0.0.1", PORT), Line).serve_forever()
