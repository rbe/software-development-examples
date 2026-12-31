# Aimee

Stores notes and finds them again. It needs Python 3, Go 1.26.7 or newer and make. With Rust 1.85 or newer, Cargo and a C compiler it is faster. The tests need Rust, pytest and the folder `collection`.

    make            build everything into bin/
    make test       build and run all tests
    make check      what every change must pass: the tests, the formatters, go vet and mypy
    make holes      look for known holes in Go and its packages, needs the network
    make race       look for data races in the Go packages, needs a C compiler on Linux
    make clean      delete bin/

The first build fetches the libraries of the splitter from crates.io and the libraries for SQLite, PDF and the login through the Go proxy. Then:

    mkdir notes
    python3 aimee.py add The ladder is in the shed.
    python3 aimee.py search "ladder and not cellar"

Files from other programs (`.md`, `.csv`, `.ics`, `.pdf`) become notes, and no note is ever replaced:

    bin/aimee-import notes samples/club.ics samples/minutes.pdf

The first PDF file takes some seconds, because the library for it is translated into machine code at every start. It gets 256 MiB of memory, one minute, and no access to the disk. A scan has no text, and a file with a password is refused.

Without Rust or a C compiler, build the programs with the commands for Go at the end of this page: Aimee then splits its texts in Python and compares vectors in Go.

`bin/aimeed` keeps the notes in a database, follows the folder of notes while it runs, and shows them in the browser, until Ctrl and C. Make a user first, then open http://127.0.0.1:8080:

    bin/aimeed user noor
    bin/aimeed

Everybody sees only their own notes. The folder of notes belongs to one person, the only user or the one in `AIMEE_OWNER`. All others add their notes in the browser or through the interface. If a database is from the time before there were owners, its notes go to that person too. After five wrong passwords, the next attempt has to wait. A browser in which somebody has logged in before has a counter of its own.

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

A note that arrives over HTTP is only in the database and has no file. Its page has a button that deletes it, and the search page can then bring back the last note that you deleted, until you log out or `aimeed` stops. A note with a file goes when its file goes. Copy the database with `sqlite3 aimee.db ".backup copy.db"`, never with `cp` while the service runs. The settings are environment variables:

| Variable | Meaning | If it is missing |
|---|---|---|
| `AIMEE_NOTES` | the folder of notes | `notes` |
| `AIMEE_OWNER` | the user to whom the folder of notes belongs | the only user; with several, `aimeed` does not start |
| `AIMEE_DB` | the file of the database, made if it is missing | `aimee.db` |
| `AIMEE_LISTEN` | the address on which it listens; `0.0.0.0` means all networks, for a container | `127.0.0.1`, this computer only |
| `AIMEE_PORT` | the port | `8080` |
| `AIMEE_ADDRESS` | the address in the browser, such as `https://aimee.example`, if a program in front adds TLS | `http://127.0.0.1:` and the port |
| `AIMEE_OIDC_ISSUER`, `AIMEE_OIDC_ID`, `AIMEE_OIDC_SECRET` | another service for the login, by OpenID Connect; register `/login/back` there | only the password |
| `AIMEE_INTERVAL` | the time between two looks, such as `2s` or `1m` | `2s` |
| `AIMEE_WORKERS` | how many notes are read at the same time | the number of CPUs |

Keep secrets out of the environment where you can: `AIMEE_OIDC_SECRET_FILE` and `AIMEE_SYNC_KEY_FILE` name a file with the secret and take the place of the variable without `_FILE`. A link in the folder of notes that leads out of it is not followed.

`docs/threats.md` says what Aimee withstands, with a test for each point, and what it does not. `SECURITY.md` says where to report a hole. The database is readable for its own account only, but it is not encrypted: encrypt the disk and the copies.

`deploy/aimeed.service` runs it as a service under systemd, and `deploy/fence.conf` takes away the rights that it does not need. The fence allows connections on this computer only, so a login through another service also needs `IPAddressAllow=` with the addresses of that service.

## Search by meaning

Without a model, Aimee searches for words. With one, it also finds a note that says the same in other words. The model runs on this computer, and needs Python, about 1 GB of memory, and `llama-server` from llama.cpp:

    python3 embed/fetch.py models/granite-278m.gguf
    llama-server -m models/granite-278m.gguf --alias granite-278m --embedding --port 8091
    python3 embed/service.py
    AIMEE_EMBED=http://127.0.0.1:8060 bin/aimeed

Each of the last three needs a terminal of its own. The interface then knows more ways to search: `by=meaning`, and `by=both` for words and meaning, which is the first choice on the search page. `by=words` finds the notes with any of the words and needs no model. While the model does not answer, `meaning` and `both` get the status 503, and the others work as before. New and changed notes get their vectors a moment later. If the name of the model (`--alias`) changes, all vectors are made again.

`python3 clients/evaluate.py collection/questions.tsv` measures how good each way is. It needs `AIMEE_SESSION`, as `ask.py` does.

| Variable | Meaning | If it is missing |
|---|---|---|
| `AIMEE_EMBED` | for `aimeed`: the address of `embed/service.py` | Aimee knows only words |
| `AIMEE_MODEL` | for `embed/service.py`: the address of `llama-server` | `http://127.0.0.1:8091` |
| `AIMEE_EMBED_PORT` | for `embed/service.py`: its port | `8060` |
| `AIMEE_EMBED_LISTEN` | for `embed/service.py`: the address on which it listens; it has no login, so never open it to other computers | `127.0.0.1`, this computer only |

A deleted note leaves the tables and the files of the database at once, vectors included. A database that is older than this has traces of earlier deletions: stop `aimeed` and run `sqlite3 aimee.db VACUUM` once. Undo keeps the last deleted note in memory for an hour, or until you log out. Copies leave after 30 days, see `docs/deleting.md`. Other devices are not reached.

## Answers to questions

With a language model, Aimee answers a question in one sentence and names the notes from which it comes, with a quote. It runs best together with the search by meaning. The model can run on this computer and then needs about 4 GB of memory:

    llama-server -m MODEL.gguf --port 8090 -c 8192 -np 2 --cache-ram 0 --reasoning off
    AIMEE_EMBED=http://127.0.0.1:8060 AIMEE_CHAT=http://127.0.0.1:8090/v1 bin/aimeed

Then the search page has a link to `/question`. Programs send `POST /ask` with `{"question"}` as `application/json` and get `200` with `{"known", "answer", "sources": [{"name", "title", "quote"}], "given"}`. `given` names the notes that the model got, at most five. `query` is there if the model also searched for a date. If the model does not answer (`503`) or the limit for today is reached (`429`), `given` is still there.

Any service with the form of chat completions and a JSON Schema for the answer works too. **The question and up to five notes then go to its provider.** Aimee prints the address at the start. With Mistral, for example, whose interface is for business customers only, with the key in a file that Git ignores:

    AIMEE_CHAT=https://api.mistral.ai/v1 AIMEE_CHAT_MODEL=ministral-8b-2512 AIMEE_CHAT_KEY_FILE=mistral.key bin/aimeed

| Variable | Meaning | If it is missing |
|---|---|---|
| `AIMEE_CHAT` | the address of the model, up to the part before `/chat/completions` | Aimee answers no questions |
| `AIMEE_CHAT_MODEL` | the name of the model | `local` |
| `AIMEE_CHAT_KEY`, or a file in `AIMEE_CHAT_KEY_FILE` | the key for a rented model, only sent over TLS or on this computer | no key |
| `AIMEE_ASK_LIMIT` | how many questions are answered on one day, for all users together | `200` |

Questions are not stored. The table `questions` has only numbers for each day: `sqlite3 -header aimee.db "SELECT * FROM questions"`.

`python3 clients/judge.py evaluation/known.tsv evaluation/fresh.tsv evaluation/dates.tsv` measures how good the answers are for the invented collection. Run it before you change the model or the prompts in `chat/prompts.go`. Read the answers too (`--all`), because it only looks for words. `chat/standin.py` takes the place of a model in the tests.

## Other assistants, and reminders

`bin/aimee-mcp` lets an assistant search in the notes of one user and read them, through the Model Context Protocol. The assistant starts it by itself and gives it two settings: `AIMEE_DB`, the database (start `bin/aimeed` once before), and `AIMEE_OWNER`, the user. It has two tools, `search` and `read_note`, and opens the database only for reading. Everything that an assistant reads goes to its model, which may run on somebody else's computer.

`bin/aimee-remind FOLDER DAYS` prints the dates in a folder of notes that come within so many days:

    bin/aimee-remind notes 14

It knows `2026-07-20`, `12 June` and `12 June 2026`.

`agent/` holds a small agent for practice and its tools. `AGENTS.md` has the rules for every agent that works on this code, `tasks/` the tasks that one has done.

## Two devices

`bin/aimee-sync` keeps the folders of notes on two devices alike, even if one of them had no network for a while. One device waits, the other one connects:

    AIMEE_DEVICE=workshop AIMEE_SYNC_KEY=... bin/aimee-sync serve
    AIMEE_DEVICE=train AIMEE_SYNC_KEY=... bin/aimee-sync once https://workshop.example
    AIMEE_DEVICE=train AIMEE_SYNC_KEY=... bin/aimee-sync follow https://workshop.example

| Variable | Meaning | If it is missing |
|---|---|---|
| `AIMEE_DEVICE` | the name of this device, letters a to z and digits | it does not start |
| `AIMEE_SYNC_KEY`, or a file in `AIMEE_SYNC_KEY_FILE` | a secret of at least 20 characters, the same on all devices | it does not start |
| `AIMEE_NOTES` | the folder of notes, which must exist | `notes` |
| `AIMEE_SYNC_PORT` | the port for `serve`, on this computer only; a program in front brings TLS | `8070` |
| `AIMEE_INTERVAL` | the time between two exchanges with `follow` | `2s` |

If a note was changed on both sides, one text keeps the name. The other one becomes a note of its own, with `-conflict-`, the device and a number in its name. Join them by hand and delete the copy. To know what is new, `aimee-sync` keeps a journal in the hidden folder `.aimee-sync` beside the notes, with their texts.

- The folder belongs to one person, and so does the key: whoever has it reads and changes every note in the folder. Several people need several folders and keys.
- Every device needs a name of its own, for good. If you restore a folder from a backup or copy it to another device, choose a name that was never used.
- Run only one `aimee-sync` for a folder at a time.
- Deletions travel too, so this is no backup.
- Notes that were added in the browser are only in the database and stay on their device. So do files that are not `.txt` or `.md`, not in UTF-8, or larger than 1 MB.
- Names that differ only in upper and lower case are two notes on Linux and one on Windows and macOS. Avoid them.

## In containers

With Podman or Docker, Aimee needs none of the languages on your computer. Put the models into `models/` as `granite-278m.gguf` (see `embed/fetch.py`) and `chat.gguf`, about 3 GB together, copy `env.example` to `.env` and change it. Then:

    podman compose build
    podman compose run --rm aimee user marit
    podman compose up -d

Open http://127.0.0.1:8080. `podman compose logs aimee` shows its messages, `podman compose down` ends and deletes the containers. The database is in the volume `aimee_data` and stays, until you delete it with `podman compose down -v`. Without the language model, start only the others: `podman compose up -d aimee embed embed-model`.

With Docker, write `docker` in place of `podman`, and copy `.containerignore` to `.dockerignore` first.

| Image | From | What is in it |
|---|---|---|
| `aimee` | `Containerfile` | only the program `aimeed` and what it needs of a system, 27 MB |
| `aimee-embed` | `embed/Containerfile` | Python and `embed/service.py` |
| `llama` | `llama/Containerfile` | `llama-server`, without a model; two containers use it |

All of them run as user 65532, without any special rights, and write only to `/data` and `/tmp`. Only `aimee` can be reached, and only from this computer. The other three are in a network without a way out. For a rented model, set `AIMEE_CHAT` in `compose.yaml` and give the key as a secret with `AIMEE_CHAT_KEY_FILE`.

A new package of `aimeed` needs a line in `.containerignore`, or the build does not find it. That is on purpose: what is not named there, such as your notes, does not get into an image.

## In public, on a rented server

`public.yaml` runs `aimeed` behind Caddy, which brings TLS and gets the certificates by itself. You need a server with Ubuntu or Debian, a name whose DNS entry leads to it, and an entry `server` in `~/.ssh/config`. Only put the invented collection there. First rehearse on your own computer, with Podman as a normal user, never with Docker:

    podman build -t localhost/aimee .
    ssh-keygen -t ed25519 -f ~/.ssh/aimee
    podman compose -f rehearsal/compose.yaml build
    sh rehearsal/begin.sh
    cat rehearsal/ssh-config >> ~/.ssh/config

The rest is the same for the rehearsal and for a real server. For a real one, leave the folder `front/practice` out, change the entry in `~/.ssh/config`, and set your name in `public.env`:

    ssh root@server sh < prepare.sh
    podman save localhost/aimee | ssh server podman load
    ssh server mkdir aimee
    cp public.env.example public.env
    scp -r front collection server:aimee/
    scp public.yaml server:aimee/compose.yaml
    scp public.env server:aimee/.env
    ssh server podman tag localhost/aimee localhost/aimee:live

On the server, in the folder `aimee`:

    podman compose run --rm aimee user fenna
    podman compose up -d

`curl -K rehearsal/visitor https://aimee.test/login` asks the server of the rehearsal. `podman compose -f rehearsal/compose.yaml down -v` deletes the rehearsal with its disk.

| File | What it does |
|---|---|
| `prepare.sh` | prepares a new server, once, as root: Podman, the account `aimee`, SSH with keys only |
| `public.yaml`, `public.env.example`, `front/Caddyfile` | what runs there, and its settings |
| `function/look.py` | a small job for a service that runs functions: does Aimee answer, and how long does the certificate last? It needs `AIMEE_ADDRESS` |
| `prices/`, `bin/aimee-bill PRICES PLAN LIMIT` | estimates the bill for a month, usual and worst, with invented prices |
| `rehearsal/` | a server, an authority for certificates and a service for functions, for practice |

## Delivered by a pipeline

`.gitea/workflows/deliver.yaml` tests every change that reaches the Git server, and delivers those on `main`. It only calls commands that also work by hand:

| Command | What it does |
|---|---|
| `sh delivery/merged.sh` | only for a pull request: merges `main` into it for this trial, so that the tests see the result |
| `make check` | tests, formatters, `go vet`, `mypy` |
| `make holes` | asks the Go vulnerability database about Go and all packages |
| `sh delivery/image.sh` | builds the image `localhost/aimee:COMMIT` and starts it once with the invented notes |
| `sh delivery/deliver.sh` | sends the image to the server, switches over, and asks from outside which version answers. Needs `AIMEE_NAME` and `DELIVERY_KEY` |
| `sh delivery/server.sh` | shows how the files on the server differ from Git; with `apply`, it makes them alike. You run this one, not the pipeline |
| `ssh server sh aimee/receive.sh back` | takes the last delivery back |

`delivery/receive.sh` lies on the server and is the only thing that the key of the pipeline can start: `load`, `release ID` and `back`. During the switch, a copy of the database is in `before.tar`, and it is deleted as soon as the new version is well. The database of a version that did not get well stays in the folder `failed` of the volume for up to seven days. `releases` says what was delivered when. `sh aimee/care.sh tidy` on the server deletes old images, 27 MB each.

`delivery/known_hosts` holds the public key of your server. `public.env` belongs into Git too, because it holds no secret.

`GET /health` answers without a login with `{"well", "version"}`, and `bin/aimeed health` asks the `aimeed` on this computer.

`AIMEE_FEATURES` switches new parts on, for some users or for all: `latest=fenna,ben` or `latest=all`. A name that a version does not know is ignored.

| Feature | What it shows | Remove the switch |
|---|---|---|
| `latest` | the five newest notes on the empty search page | when it has been on for all for a month |

A change of the database is delivered alone, before the first program that uses it, and it only adds. Otherwise there is no way back.

`pipeline/` is a Git server with a runner for practice, beside the rehearsal: `sh pipeline/begin.sh`.

## Watched and copied

Three programs on your own computer look after Aimee. Two keys on the server let them in, each with one word in front of it in `authorized_keys`, as `restrict,command="sh aimee/care.sh numbers"` and the same with `night`. `rehearsal/ssh-config` has the entries for SSH.

    sh operations/fetch.sh night              once a day: a copy, the log, the proof that the copy can be used, tidying up
    sh operations/fetch.sh deleted            every few minutes: the numbers of the notes that were deleted
    sh operations/restore.sh backups/aimee-DAY.db

`bin/aimee-alarm` runs all the time and looks at Aimee every 30 seconds. `docs/alarms.md` says what to do for each message, `docs/deleting.md` how long everything is kept.

| Variable | Meaning | If it is missing |
|---|---|---|
| `AIMEE_ADDRESS` | the address of Aimee, as visitors use it | it does not start |
| `AIMEE_ALARM_TO` | gets each message by `POST`, with the headers `Title` and `Priority`; `operations/phone.py` plays a telephone | it does not start |
| `AIMEE_NUMBERS` | a command that prints the numbers, such as `ssh server-numbers` | it looks only from outside |
| `AIMEE_BACKUPS` | the folder with the copies | `backups` |
| `AIMEE_INTERVAL` | the time between two looks | `30s` |
| `AIMEE_THROUGH` | only for the rehearsal: where the connections go | the address itself |

`aimeed` shows its numbers on the port `AIMEE_NUMBERS_PORT`, to programs on the same computer only, and not at all without this setting. `bin/aimeed numbers` prints them. The other small jobs are `copy` (a whole copy to the standard output while `aimeed` works), `deleted`, and `forget`, which prepares a copy in `AIMEE_DB` for being used.

`python3 operations/report.py` adds up the questions to the language model per week, from the newest copy. `AIMEE_PRICE_READ`, `AIMEE_PRICE_WRITTEN` (for a million tokens) and `AIMEE_MONTH_LIMIT` turn them into money. It ends with an error if something needs a look. `python3 clients/judge.py --at-least 15 evaluation/known.tsv` asks known questions.

**Start again from nothing:** order a server, run `prepare.sh`, load the images of Aimee and Caddy, run `sh delivery/server.sh apply`, then `sh operations/restore.sh` with the newest copy. The two keys have to be entered again.

## Without make, and the packages

Without make, on Windows for example, these commands build the same programs. Then copy `splitter/target/release/splitter.dll` to `bin/splitter.so`:

    go build -trimpath -o bin/ ./cmd/aimee-query
    go build -trimpath -o bin/ ./cmd/aimee-import
    go build -trimpath -o bin/ ./cmd/aimeed
    go build -trimpath -o bin/ ./cmd/aimee-sync
    go build -trimpath -o bin/ ./cmd/aimee-mcp
    go build -trimpath -o bin/ ./cmd/aimee-remind
    go build -trimpath -o bin/ ./cmd/aimee-bill
    go build -trimpath -o bin/ ./cmd/aimee-alarm
    cargo build --release --locked --manifest-path splitter/Cargo.toml

The packages in Go, from the outside to the inside. An import only leads down this table. The packages `core`, `document` and `query` are the inside: they know neither the web nor a database, and a test in `core` checks that. Why it is so stands in `docs/decisions/`.

| Package | What it knows, and nobody else |
|---|---|
| `cmd/...` | the settings, and how the parts are put together |
| `web`, `api` | pages and cookies; the form of the JSON |
| `store/sqlite`, `store/memory` | two places for notes: a database with its tables, SQL and transactions, which keeps the users too, and the memory of the program, for tests |
| `importer`, `reader`, `watch` | the formats of other programs; how files are read; how a change in the folder is noticed |
| `meaning` | how the service for vectors is asked. `meaning/standin` takes its place in the tests |
| `chat` | how a language model is asked: the prompts, the form of the answer, chat completions over HTTP. `chat/standin` takes its place in the tests |
| `nearest` | how a vector is compared with many, in Rust with the tag `rust`, otherwise in Go |
| `feature` | which new parts are switched on, and for whom |
| `login` | what a user is, how a password is checked, and which passwords are too well known; it knows nothing about notes |
| `secret` | where a key or password comes from |
| `core` | everything that Aimee does with notes: adding, removing, the ways to search. Every question names an owner. `core.Notes` says what it expects of a place for notes, and `store/storetest` checks it |
| `document` | the states of a document, and the rules for titles and file names |
| `pdf` | which library reads PDF files, and what it may do |
| `query` | the query language and what counts as a word |
| `measure` | what is counted, and how the numbers are written |
| `trace` | the number that goes with each request |
| `remind` | which dates a text names, and which of them are due |
| `sync` | when a change is new, old or in conflict, and what then stands in a note. It imports nothing of the rest. `sync/folder` knows its files, `sync/wire` its form in HTTP |

`api` and `web` ask the core and import neither of the two places. `cmd/aimeed` chooses the database. A new place for notes needs a test of a few lines that calls `storetest.Test`. A new way to search is a function of the type `core.Way`, a new kind of file one line in `formats` in the package `importer`, and a new kind of node in the query language needs a method in every `query.Visitor`.

A document goes through the states `new`, `read`, `indexed` and `searchable`, or ends in `failed`. A forbidden step stops the program, because it is a mistake in the code.

Aimee is an example from the book "Art of Coding".
