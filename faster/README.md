# Aimee

Stores notes and finds them again. It needs Python 3, Go 1.26 or newer and make. With Rust 1.85 or newer and Cargo it is faster. The tests need Rust, pytest and the folder `collection`.

    make            build everything into bin/
    make test       build and run all tests
    make clean      delete bin/

The first build fetches the libraries of the splitter from crates.io. Then:

    mkdir notes
    python3 aimee.py add The ladder is in the shed.
    python3 aimee.py search "ladder and not cellar"

`bin/split` is a small program of its own that writes one word per line. Without Rust, `make bin/aimee-query` is enough: Aimee then splits its texts in Python.

Without make, on Windows for example, these commands build the same programs. Then copy `splitter/target/release/splitter.dll` to `bin/splitter.so`:

    go build -trimpath -o bin/ ./cmd/aimee-query
    rustc --edition 2024 -O -o bin/split.exe splitter/split.rs
    cargo build --release --locked --manifest-path splitter/Cargo.toml

Aimee is an example from the book "Art of Coding".
