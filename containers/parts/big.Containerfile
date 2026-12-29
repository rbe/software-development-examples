FROM docker.io/library/golang:1.26.12-trixie
WORKDIR /src
COPY . .
RUN go build -o /usr/local/bin/aimeed ./cmd/aimeed
ENTRYPOINT ["aimeed"]
