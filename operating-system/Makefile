# make builds Aimee into bin/, make test also tests it, make clean deletes bin/.
QUERY_FILES := go.mod $(wildcard query/*.go cmd/aimee-query/*.go)
WATCH_FILES := go.mod $(wildcard watch/*.go cmd/aimeed/*.go)

.PHONY: all test clean

all: bin/aimee-query bin/aimeed bin/split

bin/aimee-query: $(QUERY_FILES)
	go build -trimpath -o bin/ ./cmd/aimee-query

bin/aimeed: $(WATCH_FILES)
	go build -trimpath -o bin/ ./cmd/aimeed

bin/split: splitter/split.rs
	mkdir -p bin
	rustc --edition 2024 -O -o bin/split splitter/split.rs

test: all
	go test ./query ./watch ./cmd/aimee-query ./cmd/aimeed
	python3 -m pytest -q

clean:
	rm -rf bin
