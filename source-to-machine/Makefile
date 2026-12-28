# make builds Aimee into bin/, make test also tests it, make clean deletes bin/.
GO_FILES := go.mod $(wildcard query/*.go cmd/aimee-query/*.go)

.PHONY: all test clean

all: bin/aimee-query bin/split

bin/aimee-query: $(GO_FILES)
	go build -trimpath -o bin/ ./cmd/aimee-query

bin/split: splitter/split.rs
	mkdir -p bin
	rustc --edition 2024 -O -o bin/split splitter/split.rs

test: all
	go test ./query ./cmd/aimee-query
	python3 -m pytest -q

clean:
	rm -rf bin
