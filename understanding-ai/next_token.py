# Shows the tokens of a text, and what a local model expects after it.
import json
import math
import sys
from urllib.request import Request, urlopen

SERVER = "http://127.0.0.1:8090"


def call(path, **data):
    request = Request(SERVER + path, json.dumps(data).encode(), {"Content-Type": "application/json"})
    with urlopen(request, timeout=300) as answer:
        return json.load(answer)


def tokens(text):
    numbers = call("/tokenize", content=text)["tokens"]
    return [call("/detokenize", tokens=[number])["content"] for number in numbers]


def expected(text, how_many):
    # Pairs of token and probability, the most probable one first.
    answer = call("/completion", prompt=text, n_predict=1,
                  n_probs=how_many, temperature=0)
    places = answer["completion_probabilities"][0]["top_logprobs"]
    return [(place["token"], math.exp(place["logprob"])) for place in places]


if __name__ == "__main__":
    text = sys.argv[1]
    print(len(tokens(text)), "tokens:", "|".join(tokens(text)))
    for token, probability in expected(text, 5):
        print(f"{probability:6.1%} {token}")
