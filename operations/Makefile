# make builds Aimee into bin/, make test also tests it, make check is what every change must pass, make holes asks the network for known holes, make race looks for data races, make clean deletes bin/.
QUERY_FILES := go.mod $(wildcard query/*.go cmd/aimee-query/*.go)
IMPORT_FILES := go.mod $(wildcard query/*.go document/*.go importer/*.go pdf/*.go cmd/aimee-import/*.go)
SERVICE_FILES := go.mod go.sum $(wildcard query/*.go document/*.go watch/*.go reader/*.go store/*/*.go core/*.go login/* secret/*.go feature/*.go api/*.go chat/*.go meaning/*.go measure/*.go trace/*.go nearest/*.go web/*.go web/*/* cmd/aimeed/*.go)
NEAREST_FILES := nearest/Cargo.toml nearest/Cargo.lock nearest/src/lib.rs
SYNC_FILES := go.mod $(wildcard secret/*.go sync/*.go sync/*/*.go cmd/aimee-sync/*.go)
MCP_FILES := go.mod go.sum $(wildcard query/*.go document/*.go core/*.go login/* nearest/*.go store/*/*.go cmd/aimee-mcp/*.go)
REMIND_FILES := go.mod $(wildcard query/*.go document/*.go watch/*.go reader/*.go remind/*.go cmd/aimee-remind/*.go)
ALARM_FILES := go.mod $(wildcard cmd/aimee-alarm/*.go)
BILL_FILES := go.mod $(wildcard cmd/aimee-bill/*.go)
RUST_FILES := splitter/Cargo.toml splitter/Cargo.lock splitter/src/lib.rs
SUFFIX := $(if $(filter Darwin,$(shell uname)),dylib,so)

.PHONY: all test check holes race clean

all: bin/aimee-query bin/aimee-import bin/aimeed bin/aimee-sync bin/aimee-mcp bin/aimee-remind bin/aimee-bill bin/aimee-alarm bin/splitter.so

bin/aimee-query: $(QUERY_FILES)
	go build -trimpath -o bin/ ./cmd/aimee-query

bin/aimee-import: $(IMPORT_FILES)
	go build -trimpath -o bin/ ./cmd/aimee-import

bin/aimeed: $(SERVICE_FILES) bin/libnearest.a
	go build -trimpath -tags rust -o bin/ ./cmd/aimeed

bin/libnearest.a: $(NEAREST_FILES)
	mkdir -p bin
	cargo build --release --locked --manifest-path nearest/Cargo.toml
	cp nearest/target/release/libnearest.a bin/libnearest.a

bin/aimee-sync: $(SYNC_FILES)
	go build -trimpath -o bin/ ./cmd/aimee-sync

bin/aimee-mcp: $(MCP_FILES)
	go build -trimpath -o bin/ ./cmd/aimee-mcp

bin/aimee-remind: $(REMIND_FILES)
	go build -trimpath -o bin/ ./cmd/aimee-remind

bin/aimee-bill: $(BILL_FILES)
	go build -trimpath -o bin/ ./cmd/aimee-bill

bin/aimee-alarm: $(ALARM_FILES)
	go build -trimpath -o bin/ ./cmd/aimee-alarm

bin/splitter.so: $(RUST_FILES)
	mkdir -p bin
	cargo build --release --locked --manifest-path splitter/Cargo.toml
	cp splitter/target/release/libsplitter.$(SUFFIX) bin/splitter.so

test: all
	go test -tags rust ./feature ./measure ./trace ./cmd/aimee-alarm ./nearest ./meaning ./chat ./query ./document ./core ./login ./secret ./importer ./pdf ./watch ./reader ./store/... ./api ./web ./sync/... ./cmd/aimee-query ./cmd/aimee-import ./cmd/aimeed ./cmd/aimee-sync ./cmd/aimee-mcp ./remind ./cmd/aimee-remind ./cmd/aimee-bill
	python3 -m pytest -q

check: test
	test -z "$$(gofmt -l .)"
	go vet ./...
	cargo fmt --check --manifest-path splitter/Cargo.toml
	cargo fmt --check --manifest-path nearest/Cargo.toml
	python3 -m mypy --strict aimee.py

# Looks with the Go that builds the image, because that one is delivered. Needs the network.
holes:
	GOTOOLCHAIN=go$$(sed -n 's/^FROM .*golang:\([0-9.]*\).*/\1/p' Containerfile) \
		go run golang.org/x/vuln/cmd/govulncheck@v1.11.0 ./...

race:
	go test -race ./measure ./nearest ./meaning ./chat ./query ./document ./core ./login ./watch ./reader ./store/... ./api ./web ./sync/...

clean:
	rm -rf bin
