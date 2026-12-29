"""Start with `python3 wordmodel.py collection` and, with llama-server running, `python3 next_token.py TEXT`"""
import json
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
COLLECTION = next(folder / "collection" for folder in HERE.parents if (folder / "collection").is_dir())
failures = []


def check(name, expected, found):
    print("ok     " if expected == found else "FAILED ", name)
    if expected != found:
        print("  expected:", expected)
        print("  found:   ", found)
        failures.append(name)


def run(folder, *command, text=""):
    return subprocess.run([sys.executable, *command], cwd=folder, capture_output=True, encoding="utf-8", timeout=60, input=text)


def word_model(folder):
    def notes(*options):
        return run(folder, "wordmodel.py", "collection", *options).stdout.splitlines()
    check("one word", ["- The PIN is right.", "- The library card is dim. Tyres for six weeks.",
                       "- The valve is Thursday now. Paper every second week."], [notes()[i] for i in (0, 2, 5)])
    check("the same again", notes(), notes())
    check("two words", "- The library card is in the cellar.", notes("2")[0])
    check("temperature 0", ["- The shop recommends"] * 6, notes("1", "0"))
    check("temperature 3", "- Restaurant Anker keeps its terrace open in winter, with basil. Sounds wrong, tastes right.", notes("1", "3")[1])
    code = ("from pathlib import Path; from notes import read_folder; from wordmodel import *; "
            "notes, _ = read_folder(Path('collection')); texts = [body_of(t) for t in notes.values()]; "
            "one, two = learn(texts, 1), learn(texts, 2); "
            "print(two['behind the'], one['behind'], len(two), sum(len(f) > 1 for f in two.values()))")
    check("the counts", "{'shelf': 1, 'washing': 1} {'the': 2} 614 18", run(folder, "-c", code).stdout.strip())
    check("copies", ["1 words before: 44 of 1000", "2 words before: 493 of 1000", "3 words before: 872 of 1000"],
          run(folder, "copies.py").stdout.splitlines())


class Stub(BaseHTTPRequestHandler):
    # Stands in for llama-server, so that the test needs no model. It remembers what it was sent.
    sent = []

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.sent.append(data)
        answer = {"/tokenize": {"tokens": [1, 2]}, "/detokenize": {"content": f"<{data.get('tokens')}>"},
                  "/completion": {"completion_probabilities": [{"top_logprobs": [{"token": " river", "logprob": -0.6931}]}]},
                  "/v1/chat/completions": {"choices": [{"message": {"content": f" {len(data.get('messages', []))} "}}]}}[self.path]
        body = json.dumps(answer).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def programs_for_the_server(folder):
    server = HTTPServer(("127.0.0.1", 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    path = folder / "next_token.py"
    source = path.read_text(encoding="utf-8")
    path.write_text(source.replace("127.0.0.1:8090", f"127.0.0.1:{server.server_port}"), encoding="utf-8")
    check("next_token.py", ["2 tokens: <[1]>|<[2]>", " 50.0%  river"], run(folder, "next_token.py", "by the").stdout.splitlines())
    check("each on its own", ["> A", "1", "> B", "1"], run(folder, "ask.py", "A", "B").stdout.splitlines())
    check("one conversation", ["> A", "1", "> B", "3"], run(folder, "ask.py", "--together", "A", "B").stdout.splitlines())
    questions = (folder / "questions.txt").read_text(encoding="utf-8")
    check("ten questions", 20, len(run(folder, "ask.py", text=questions).stdout.splitlines()))
    server.shutdown()


with tempfile.TemporaryDirectory() as temporary:
    copy = Path(temporary).resolve() / "code"
    shutil.copytree(HERE, copy, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(COLLECTION, copy / "collection", dirs_exist_ok=True)
    word_model(copy)
    programs_for_the_server(copy)
sys.exit(f"{len(failures)} failed" if failures else 0)
