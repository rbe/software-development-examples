# make builds Aimee into bin/, make test also tests it, make race looks for data races, make clean deletes bin/.
QUERY_FILES := go.mod $(wildcard query/*.go cmd/aimee-query/*.go)
SERVICE_FILES := go.mod go.sum $(wildcard query/*.go watch/*.go reader/*.go api/*.go store/*.go web/*.go web/*/* cmd/aimeed/*.go)
RUST_FILES := splitter/Cargo.toml splitter/Cargo.lock splitter/src/lib.rs
SUFFIX := $(if $(filter Darwin,$(shell uname)),dylib,so)

.PHONY: all test race clean

all: bin/aimee-query bin/aimeed bin/splitter.so

bin/aimee-query: $(QUERY_FILES)
	go build -trimpath -o bin/ ./cmd/aimee-query

bin/aimeed: $(SERVICE_FILES)
	go build -trimpath -o bin/ ./cmd/aimeed

bin/splitter.so: $(RUST_FILES)
	mkdir -p bin
	cargo build --release --locked --manifest-path splitter/Cargo.toml
	cp splitter/target/release/libsplitter.$(SUFFIX) bin/splitter.so

test: all
	go test ./query ./watch ./reader ./index ./api ./store ./web ./cmd/aimee-query ./cmd/aimeed
	python3 -m pytest -q

race:
	go test -race ./query ./watch ./reader ./index ./api ./store ./web

clean:
	rm -rf bin
