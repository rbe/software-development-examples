# make builds Aimee into bin/, make test also tests it, make clean deletes bin/.
GO_FILES := go.mod $(wildcard query/*.go cmd/aimee-query/*.go)
RUST_FILES := splitter/Cargo.toml splitter/Cargo.lock splitter/src/lib.rs
SUFFIX := $(if $(filter Darwin,$(shell uname)),dylib,so)

.PHONY: all test clean

all: bin/aimee-query bin/split bin/splitter.so

bin/aimee-query: $(GO_FILES)
	go build -trimpath -o bin/ ./cmd/aimee-query

bin/split: splitter/split.rs
	mkdir -p bin
	rustc --edition 2024 -O -o bin/split splitter/split.rs

bin/splitter.so: $(RUST_FILES)
	mkdir -p bin
	cargo build --release --locked --manifest-path splitter/Cargo.toml
	cp splitter/target/release/libsplitter.$(SUFFIX) bin/splitter.so

test: all
	go test ./query ./cmd/aimee-query
	python3 -m pytest -q

clean:
	rm -rf bin
