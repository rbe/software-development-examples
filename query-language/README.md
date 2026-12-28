# Aimee

Stores notes and finds them again. It needs Python 3, and Go to build the search.

    go build -o bin/ ./cmd/aimee-query
    mkdir notes
    python3 aimee.py add The ladder is in the shed.
    python3 aimee.py search "ladder and not cellar"

The tests of the query language run with `go test ./query`. The others need pytest and the folder `collection`:

    python3 -m pytest

Aimee is an example from the book "Art of Coding".
