# Aimee

Stores notes and finds them again. It needs Python 3, Go 1.26 or newer and make. With Rust 1.85 or newer and Cargo it is faster. The tests need Rust, pytest and the folder `collection`.

    make            build everything into bin/
    make test       build and run all tests
    make race       look for data races in the Go packages, needs a C compiler on Linux
    make clean      delete bin/

The first build fetches the libraries of the splitter from crates.io and the database SQLite through the Go proxy. Then:

    mkdir notes
    python3 aimee.py add The ladder is in the shed.
    python3 aimee.py search "ladder and not cellar"

Without Rust, `make bin/aimee-query bin/aimeed` is enough: Aimee then splits its texts in Python.

`bin/aimeed` keeps the notes in a database, follows the folder of notes while it runs, and shows them in the browser at http://127.0.0.1:8080, until Ctrl and C. It listens on this computer only, because it has no login yet. Programs get the same notes as JSON:

| Request | Answer |
|---|---|
| `GET /search?q=QUERY` | `200`, `{"query", "hits": [{"source", "title", "score", "excerpt"}]}`, at most 100 hits, the best first |
| `GET /notes/NAME` | `200`, `{"name", "title", "text"}` |
| `POST /notes` with `{"title", "text"}` as `application/json` | `201`, `{"name"}`, and the address in `Location` |

A request that does not work gets a status from 400 and `{"error"}`, with a `"position"` if there is a mistake in the query. New fields may be added at any time, so ignore those you do not know.

    curl 'http://127.0.0.1:8080/search?q=ladder'
    python3 clients/ask.py ladder not cellar

A note that arrives over HTTP is only in the database and has no file. Copy the database with `sqlite3 aimee.db ".backup copy.db"`, never with `cp` while the service runs. The settings are environment variables:

| Variable | Meaning | If it is missing |
|---|---|---|
| `AIMEE_NOTES` | the folder of notes | `notes` |
| `AIMEE_DB` | the file of the database, made if it is missing | `aimee.db` |
| `AIMEE_PORT` | the port | `8080` |
| `AIMEE_INTERVAL` | the time between two looks, such as `2s` or `1m` | `2s` |
| `AIMEE_WORKERS` | how many notes are read at the same time | the number of CPUs |

`deploy/aimeed.service` runs it as a service under systemd, and `deploy/fence.conf` takes away the rights that it does not need.

Without make, on Windows for example, these commands build the same programs. Then copy `splitter/target/release/splitter.dll` to `bin/splitter.so`:

    go build -trimpath -o bin/ ./cmd/aimee-query
    go build -trimpath -o bin/ ./cmd/aimeed
    cargo build --release --locked --manifest-path splitter/Cargo.toml

Aimee is an example from the book "Art of Coding".
