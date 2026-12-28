# Aimee

Stores notes and finds them again. It needs Python 3, and Go to build the search.

    go build -o bin/ ./cmd/aimee-query
    mkdir notes
    python3 aimee.py add The ladder is in the shed.
    python3 aimee.py search "ladder and not cellar"

Files from other programs (`.md`, `.csv`, `.ics`) become notes with

    go build -o bin/ ./cmd/aimee-import
    bin/aimee-import notes samples/club.ics

The tests in Go run with `go test ./...`. The others need pytest and the folder `collection`:

    python3 -m pytest

The folders `requests` and `answers` hold what was sent to an AI and what came back, word for word.
The answers contain faults and are not part of Aimee.

Aimee is an example from the book "Art of Coding".
