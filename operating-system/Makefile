# make builds Aimee into bin/, make test also tests it, make clean deletes bin/.
GO_FILES := go.mod $(wildcard query/*.go cmd/aimee-query/*.go)
WATCH_FILES := go.mod $(wildcard watch/*.go cmd/aimeed/*.go)
RUST_FILES := splitter/Cargo.toml splitter/Cargo.lock splitter/src/lib.rs
SUFFIX := $(if $(filter Darwin,$(shell uname)),dylib,so)

.PHONY: all test clean

all: bin/aimee-query bin/aimeed bin/split bin/splitter.so

bin/aimee-query: $(GO_FILES)
	go build -trimpath -o bin/ ./cmd/aimee-query

bin/aimeed: $(WATCH_FILES)
	go build -trimpath -o bin/ ./cmd/aimeed

bin/split: splitter/split.rs
	mkdir -p bin
	rustc --edition 2024 -O -o bin/split splitter/split.rs

bin/splitter.so: $(RUST_FILES)
	mkdir -p bin
	cargo build --release --locked --manifest-path splitter/Cargo.toml
	cp splitter/target/release/libsplitter.$(SUFFIX) bin/splitter.so

test: all
	go test ./query ./watch ./cmd/aimee-query ./cmd/aimeed
	python3 -m pytest -q

clean:
	rm -rf bin
