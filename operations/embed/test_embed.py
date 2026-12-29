"""The service in front of the model, with a stand-in for the model itself."""
import json
import threading
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request

import pytest

import service
import standin
from pieces import cut

LONG = "The meeting began at eight. " * 30 + "The key is with Vera. " + "Nobody had a question. " * 30


def test_a_short_text_stays_whole():
    assert cut("Bin day is Thursday now.") == [(0, 24)]
    assert cut("") == [(0, 0)]


@pytest.mark.parametrize("text", [LONG, "x" * 1000, "Äpfel, 梨. " * 200, "One line\n\n" * 90, "a. " * 500])
def test_pieces_cover_everything(text):
    pieces = cut(text)
    assert pieces[0][0] == 0 and pieces[-1][1] == len(text)
    assert all(0 < end - start <= 400 for start, end in pieces)
    for (start, end), (next_start, next_end) in zip(pieces, pieces[1:]):
        assert start < next_start <= end < next_end


def test_neighbors_share_a_sentence():
    text = "One two. " * 100
    (_, end), (start, _) = cut(text)[:2]
    assert text[start:end] == "One two. "


@pytest.fixture
def ask(monkeypatch):
    model = standin.serve(0)
    server = ThreadingHTTPServer(("127.0.0.1", 0), service.Handler)
    monkeypatch.setattr(service, "MODEL", f"http://127.0.0.1:{model.server_port}")
    for one in (model, server):
        threading.Thread(target=one.serve_forever, daemon=True).start()

    def ask(path, data=None):
        body = None if data is None else json.dumps(data).encode()
        request = Request(f"http://127.0.0.1:{server.server_port}{path}", body)
        try:
            with service.opener.open(request, timeout=5) as answer:
                return answer.status, json.load(answer)
        except HTTPError as error:
            return error.code, json.load(error)

    ask.stop_model = lambda: (model.shutdown(), model.server_close())
    yield ask
    server.shutdown()
    server.server_close()
    ask.stop_model()


def test_answers(ask):
    assert ask("/model") == (200, {"model": "stand-in"})
    status, answer = ask("/question", {"text": "Who has the key?"})
    assert status == 200 and sum(number ** 2 for number in answer["vector"]) == pytest.approx(1)
    status, answer = ask("/document", {"title": "Minutes", "text": LONG})
    assert status == 200 and len(answer["pieces"]) > 3
    about_key = [LONG[p["start"]:p["start"] + p["length"]] for p in answer["pieces"] if p["vector"][1] > 0.5]
    assert about_key and all("key" in text for text in about_key)


def test_refusals(ask):
    assert ask("/question", {"text": "x" * 701})[0] == 422
    assert ask("/question", {"words": "x"})[0] == 400
    assert ask("/question", [1])[0] == 400
    assert ask("/nowhere")[0] == 404
    ask.stop_model()
    assert ask("/model")[0] == 502
    assert ask("/question", {"text": "x"})[0] == 502
