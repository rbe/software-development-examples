# Aimee

Stores notes and finds them again. It needs Python 3, Go 1.26.7 or newer and make. With Rust 1.85 or newer and Cargo it is faster. The tests need Rust, pytest and the folder `collection`.

    make            build everything into bin/
    make test       build and run all tests
    make race       look for data races in the Go packages, needs a C compiler on Linux
    make clean      delete bin/

The first build fetches the libraries of the splitter from crates.io and the libraries for SQLite, PDF and the login through the Go proxy. Then:

    mkdir notes
    python3 aimee.py add The ladder is in the shed.
    python3 aimee.py search "ladder and not cellar"

Files from other programs (`.md`, `.csv`, `.ics`, `.pdf`) become notes, and no note is ever replaced:

    bin/aimee-import notes samples/club.ics samples/minutes.pdf

The first PDF file takes some seconds, because the library for it is translated into machine code at every start. It gets 256 MiB of memory, one minute, and no access to the disk. A scan has no text, and a file with a password is refused.

Without Rust, `make bin/aimee-query bin/aimee-import bin/aimeed` is enough: Aimee then splits its texts in Python.

`bin/aimeed` keeps the notes in a database, follows the folder of notes while it runs, and shows them in the browser, until Ctrl and C. Make a user first, then open http://127.0.0.1:8080:

    bin/aimeed user noor
    bin/aimeed

Everybody who can log in sees all notes. After five wrong passwords, the next attempt has to wait. A browser in which somebody has logged in before has a counter of its own.

Programs get the same notes as JSON, with the cookie of a login:

| Request | Answer |
|---|---|
| `GET /search?q=QUERY` | `200`, `{"query", "hits": [{"source", "title", "score", "excerpt"}]}`, at most 100 hits, the best first |
| `GET /notes/NAME` | `200`, `{"name", "title", "text"}` |
| `POST /notes` with `{"title", "text"}` as `application/json` | `201`, `{"name"}`, and the address in `Location` |

A request that does not work gets a status from 400 and `{"error"}`, with a `"position"` if there is a mistake in the query. New fields may be added at any time, so ignore those you do not know.

    curl -c cookies.txt -d name=noor --data-urlencode 'password=...' http://127.0.0.1:8080/login
    curl -b cookies.txt 'http://127.0.0.1:8080/search?q=ladder'
    AIMEE_SESSION=... python3 clients/ask.py ladder not cellar

A note that arrives over HTTP is only in the database and has no file. Copy the database with `sqlite3 aimee.db ".backup copy.db"`, never with `cp` while the service runs. The settings are environment variables:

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

The packages in Go, from the outside to the inside. An import only leads down this table, and `go list` shows it.

| Package | What it knows, and nobody else |
|---|---|
| `cmd/...` | the settings, and how the parts are put together |
| `web`, `api` | pages, login and cookies; the form of the JSON |
| `search` | which documents come first, how many, and what is shown of them |
| `store` | the database: its tables, SQL and transactions |
| `importer`, `reader`, `watch` | the formats of other programs; how files are read; how a change in the folder is noticed |
| `document` | the states of a document, and the rules for titles and file names |
| `pdf` | which library reads PDF files, and what it may do |
| `query` | the query language and what counts as a word |

A document goes through the states `new`, `read`, `indexed` and `searchable`, or ends in `failed`. A forbidden step stops the program, because it is a mistake in the code.

The folders `choice` (two PDF libraries that were not chosen, and three for Python) and `legacy` (an old program in C) belong to the chapter "Libraries, legacy code and open source" and not to Aimee.

Aimee is an example from the book "Art of Coding".
