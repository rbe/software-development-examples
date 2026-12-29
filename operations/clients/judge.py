# Measures how good the answers are: python3 clients/judge.py evaluation/known.tsv
# aimeed must be running with the collection and a language model. AIMEE_SESSION is the value of the cookie
# "session" from a login. With --all, every answer is printed, otherwise only those that went wrong.
# --at-least 15 ends with an error if fewer questions than that went well in every respect.
import argparse
import csv
import json
import os
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

SERVICE = os.environ.get("AIMEE_SERVICE", "http://127.0.0.1:8080")
SESSION = os.environ.get("AIMEE_SESSION", "")


def ask(question: str) -> tuple[dict, float]:
    """Return the reply of Aimee and the seconds that it took."""
    request = Request(f"{SERVICE}/ask", json.dumps({"question": question}).encode(),
                      {"Content-Type": "application/json", "Cookie": f"session={SESSION}"})
    start = time.monotonic()
    try:
        with urlopen(request, timeout=120) as response:
            reply = json.load(response)
    except HTTPError as problem:
        sys.exit(f"Status {problem.code}: {json.load(problem).get('error')}")
    return reply, time.monotonic() - start


def says(answer: str, wanted: str) -> bool:
    """Look for words in an answer: "80 & 120" needs both, "three|3" one of them."""
    answer = answer.casefold()
    return all(any(word.strip().casefold() in answer for word in part.split("|")) for part in wanted.split("&"))


def judge(reply: dict, row: dict[str, str]) -> dict[str, bool]:
    """Say for one question which of the four things went well."""
    right = row["notes"].split()
    sources = [source["name"] for source in reply["sources"]]
    if not right:
        return {"I don't know": not reply["known"]}
    return {
        "right note given to the model": bool(set(right) & set(reply["given"])),
        "right note named first": sources[:1] != [] and sources[0] in right,
        "right words in the answer": reply["known"] and says(reply["answer"], row["in the answer"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--at-least", type=int, default=0, metavar="NUMBER")
    wanted = parser.parse_args()
    times, right = [], 0
    for name in wanted.files:
        counts: dict[str, list[bool]] = {}
        with open(name, encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file, delimiter="\t"):
                reply, took = ask(row["question"])
                times.append(took)
                verdict = judge(reply, row)
                right += all(verdict.values())
                for what, good in verdict.items():
                    counts.setdefault(what, []).append(good)
                if wanted.all or not all(verdict.values()):
                    first = f' [{reply["sources"][0]["name"]}]' if reply["sources"] else ""
                    print(f'  {"ok   " if all(verdict.values()) else "WRONG"} {row["question"]} ({took:.1f} s)\n        {reply["answer"]}{first}', flush=True)
        for what, results in counts.items():
            print(f"{what:30} {sum(results):2} of {len(results)}")
    print(f"{'seconds, middle and longest':30} {sorted(times)[len(times) // 2]:.1f} and {max(times):.1f}")
    if right < wanted.at_least:
        sys.exit(f"Only {right} questions went well, at least {wanted.at_least} should")


if __name__ == "__main__":
    main()
