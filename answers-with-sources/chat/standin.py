# Takes the place of a language model in the tests, in the form of chat completions: python3 chat/standin.py [PORT] [SECONDS]
# It understands nothing. It takes the note that shares most long words with the question and repeats a sentence.
import json
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

WAIT = float(sys.argv[2]) if len(sys.argv) > 2 else 0


def words(text: str) -> set[str]:
    return {word for word in re.findall(r"\w+", text.casefold()) if len(word) > 3}


def answer(text: str) -> dict[str, Any]:
    notes, question = text.rsplit("Question: ", 1)
    best, number, sentence = 0, 0, ""
    for block in re.split(r"(?m)^(?=Note \d: )", notes)[1:]:
        head, _, body = block.split("\n", 2)
        for line in [head.split(": ", 1)[1], *re.split(r"(?<=\.)\s+", body)]:
            shared = len(words(line) & words(question))
            if shared > best:
                best, number, sentence = shared, int(head[5]), line.strip()
    if not best:
        return {"answer": "I don't know", "sources": []}
    return {"answer": sentence, "sources": [{"note": number, "quote": sentence}]}


def query(text: str) -> dict[str, str]:
    return {"query": "terrace since:2026-06 before:2026-07" if "June" in text else ""}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        text = request["messages"][1]["content"]
        fields = request["response_format"]["json_schema"]["schema"]["properties"]
        time.sleep(WAIT)
        content = json.dumps(answer(text) if "sources" in fields else query(text))
        body = json.dumps({"choices": [{"message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
                           "usage": {"prompt_tokens": len(text) // 4, "completion_tokens": len(content) // 4}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_: Any) -> None:
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8090), Handler)
    print(f"Stand-in for a model on http://127.0.0.1:{server.server_port}", flush=True)
    server.serve_forever()
