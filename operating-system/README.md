# Aimee

Stores notes and finds them again. It needs Python 3, Go 1.26 or newer, Rust 1.85 or newer and make. The tests also need pytest and the folder `collection`.

    make            build everything into bin/
    make test       build and run all tests
    make clean      delete bin/

Then:

    mkdir notes
    python3 aimee.py add The ladder is in the shed.
    python3 aimee.py search "ladder and not cellar"

`bin/aimeed` watches the folder and prints what is new, changed or deleted, until Ctrl and C. Its settings are environment variables:

| Variable | Meaning | If it is missing |
|---|---|---|
| `AIMEE_NOTES` | the folder of notes | `notes` |
| `AIMEE_INTERVAL` | the time between two looks, such as `2s` or `1m` | `2s` |

`deploy/aimeed.service` runs it as a service under systemd, and `deploy/fence.conf` takes away the rights that it does not need.

Without make, on Windows for example, these commands build the same programs:

    go build -trimpath -o bin/ ./cmd/aimee-query
    go build -trimpath -o bin/ ./cmd/aimeed
    rustc --edition 2024 -O -o bin/split.exe splitter/split.rs

Aimee is an example from the book "Art of Coding".
