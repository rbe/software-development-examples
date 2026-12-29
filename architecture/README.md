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

Files from other programs (`.md`, `.csv`, `.ics`) become notes, and no note is ever replaced:

    bin/aimee-import notes samples/club.ics

Without Rust, `make bin/aimee-query bin/aimee-import bin/aimeed` is enough: Aimee then splits its texts in Python.

`bin/aimeed` keeps the notes in a database, follows the folder of notes while it runs, and shows them in the browser, until Ctrl and C. Make a user first, then open http://127.0.0.1:8080:

    bin/aimeed user noor
    bin/aimeed

Everybody who can log in sees all notes. After five wrong passwords, the next attempt has to wait. A browser in which somebody has logged in before has a counter of its own.

Programs get the same notes as JSON, with the cookie of a login:

| Request | Answer |
|---|---|
| `GET /search?q=QUERY`, and `&by=newest` for the newest notes first | `200`, `{"query", "hits": [{"source", "title", "score", "excerpt"}]}`, at most 100 hits, the best first unless you ask for the newest |
| `GET /notes/NAME` | `200`, `{"name", "title", "text"}` |
| `POST /notes` with `{"title", "text"}` as `application/json` | `201`, `{"name"}`, and the address in `Location` |

A request that does not work gets a status from 400 and `{"error"}`, with a `"position"` if there is a mistake in the query. New fields may be added at any time, so ignore those you do not know.

    curl -c cookies.txt -d name=noor --data-urlencode 'password=...' http://127.0.0.1:8080/login
    curl -b cookies.txt 'http://127.0.0.1:8080/search?q=ladder'
    AIMEE_SESSION=... python3 clients/ask.py ladder not cellar

A note that arrives over HTTP is only in the database and has no file. Its page has a button that deletes it, and the search page can then bring back the last note that you deleted, until `aimeed` stops. A note with a file goes when its file goes. Copy the database with `sqlite3 aimee.db ".backup copy.db"`, never with `cp` while the service runs. The settings are environment variables:

| Variable | Meaning | If it is missing |
|---|---|---|
| `AIMEE_NOTES` | the folder of notes | `notes` |
| `AIMEE_DB` | the file of the database, made if it is missing | `aimee.db` |
| `AIMEE_PORT` | the port | `8080` |
| `AIMEE_ADDRESS` | the address in the browser, such as `https://aimee.example`, if a program in front adds TLS | `http://127.0.0.1:` and the port |
| `AIMEE_OIDC_ISSUER`, `AIMEE_OIDC_ID`, `AIMEE_OIDC_SECRET` | another service for the login, by OpenID Connect; register `/login/back` there | only the password |
| `AIMEE_INTERVAL` | the time between two looks, such as `2s` or `1m` | `2s` |
| `AIMEE_WORKERS` | how many notes are read at the same time | the number of CPUs |

`deploy/aimeed.service` runs it as a service under systemd, and `deploy/fence.conf` takes away the rights that it does not need. The fence allows connections on this computer only, so a login through another service also needs `IPAddressAllow=` with the addresses of that service.

Without make, on Windows for example, these commands build the same programs. Then copy `splitter/target/release/splitter.dll` to `bin/splitter.so`:

    go build -trimpath -o bin/ ./cmd/aimee-query
    go build -trimpath -o bin/ ./cmd/aimee-import
    go build -trimpath -o bin/ ./cmd/aimeed
    cargo build --release --locked --manifest-path splitter/Cargo.toml

The packages in Go, from the outside to the inside. An import only leads down this table. The packages `core`, `document` and `query` are the inside: they know neither the web nor a database, and a test in `core` checks that. Why it is so stands in `docs/decisions/`.

| Package | What it knows, and nobody else |
|---|---|
| `cmd/...` | the settings, and how the parts are put together |
| `web`, `api` | pages and cookies; the form of the JSON |
| `store/sqlite`, `store/memory` | two places for notes: a database with its tables, SQL and transactions, which keeps the users too, and the memory of the program, for tests |
| `importer`, `reader`, `watch` | the formats of other programs; how files are read; how a change in the folder is noticed |
| `login` | what a user is, and how a password is checked; it knows nothing about notes |
| `core` | everything that Aimee does with notes: adding, removing, the ways to search. `core.Notes` says what it expects of a place for notes, and `store/storetest` checks it |
| `document` | the states of a document, and the rules for titles and file names |
| `query` | the query language and what counts as a word |

`api` and `web` ask the core and import neither of the two places. `cmd/aimeed` chooses the database. A new place for notes needs a test of a few lines that calls `storetest.Test`. A new way to search is a function of the type `core.Way`, a new kind of file one line in `formats` in the package `importer`, and a new kind of node in the query language needs a method in every `query.Visitor`.

A document goes through the states `new`, `read`, `indexed` and `searchable`, or ends in `failed`. A forbidden step stops the program, because it is a mistake in the code.

Aimee is an example from the book "Art of Coding".
